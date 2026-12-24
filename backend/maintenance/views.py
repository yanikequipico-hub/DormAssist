from datetime import date

from django.conf import settings
from django.db import transaction
from django.db.models import Count
from django.http import FileResponse
from django.shortcuts import get_object_or_404
from rest_framework import mixins, status
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.viewsets import GenericViewSet, ModelViewSet

from accounts.permissions import IsAdministratorOrReadOnly, IsStudent
from config.exceptions import ConflictError

from . import services
from .models import Attachment, Category, MaintenanceRequest, Priority, RequestStatus
from .serializers import (
    AttachmentSerializer,
    CancelSerializer,
    CategorySerializer,
    PriorityOverrideSerializer,
    RequestDetailSerializer,
    RequestListSerializer,
    RequestWriteSerializer,
    StatusHistorySerializer,
    VerifySerializer,
)
from .uploads import clean_file_name, validate_photo


class CategoryViewSet(ModelViewSet):
    serializer_class = CategorySerializer
    permission_classes = [IsAdministratorOrReadOnly]
    http_method_names = ['get', 'post', 'patch', 'delete', 'head', 'options']
    query_filters = {'is_active': ('is_active', bool)}
    search_fields = ['category_name', 'description']
    ordering_fields = ['category_name', 'is_active']
    queryset = Category.objects.annotate(request_count=Count('maintenance_requests')).order_by('category_name')


class RequestViewSet(
    mixins.CreateModelMixin, mixins.ListModelMixin, mixins.RetrieveModelMixin, GenericViewSet
):
    """Maintenance requests. There is no DELETE: records are cancelled to keep the history."""

    query_filters = {
        'status': ('status', RequestStatus),
        'priority': ('priority', Priority),
        'category': ('category_id', int),
        'building': ('room__building_id', int),
        'room': ('room_id', int),
        'safety_hazard': ('safety_hazard', bool),
        'created_from': ('created_at__date__gte', date),
        'created_to': ('created_at__date__lte', date),
    }
    search_fields = [
        '=request_id', 'title', 'description', 'student__full_name', 'room__room_number',
        'room__building__building_name',
    ]
    ordering_fields = ['request_id', 'created_at', 'updated_at', 'status', 'title', 'priority_rank']

    def get_permissions(self):
        if self.action in ('create', 'verify'):
            return [IsStudent()]
        return super().get_permissions()

    def get_serializer_class(self):
        return RequestListSerializer if self.action == 'list' else RequestDetailSerializer

    def get_queryset(self):
        queryset = (
            MaintenanceRequest.objects.visible_to(self.request.user)
            .with_priority_rank()
            .select_related('student', 'room__building', 'category', 'equipment')
            .prefetch_related('work_orders__technician')
        )
        if self.action != 'list':
            queryset = queryset.select_related('feedback').prefetch_related(
                'attachments__uploaded_by', 'work_orders__attachments__uploaded_by', 'status_history__changed_by'
            )
        return queryset

    def detail_response(self, pk, status_code=status.HTTP_200_OK):
        """Return the freshly loaded request after a change."""
        item = self.get_queryset().get(pk=pk)
        return Response(RequestDetailSerializer(item, context=self.get_serializer_context()).data, status_code)

    def create(self, request):
        serializer = RequestWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        item = services.create_request(request.user, **serializer.validated_data)
        return self.detail_response(item.pk, status.HTTP_201_CREATED)

    def partial_update(self, request, pk=None):
        item = self.get_object()
        if request.user.is_technician:
            raise PermissionDenied('Technicians update repairs through their work orders.')
        if request.user.is_administrator:
            serializer = PriorityOverrideSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            services.override_priority(item.pk, serializer.validated_data['priority'], request.user)
        else:
            serializer = RequestWriteSerializer(item, data=request.data, partial=True)
            serializer.is_valid(raise_exception=True)
            services.edit_request(item.pk, **serializer.validated_data)
        return self.detail_response(item.pk)

    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        item = self.get_object()
        if request.user.is_technician:
            raise PermissionDenied('Technicians cannot cancel maintenance requests.')
        serializer = CancelSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        services.cancel_request(item.pk, request.user, serializer.validated_data.get('remarks', ''))
        return self.detail_response(item.pk)

    @action(detail=True, methods=['post'])
    def verify(self, request, pk=None):
        item = self.get_object()
        serializer = VerifySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        services.verify_request(item.pk, request.user, **serializer.validated_data)
        return self.detail_response(item.pk)

    @action(detail=True)
    def history(self, request, pk=None):
        rows = self.get_object().status_history.all()
        return Response(StatusHistorySerializer(rows, many=True).data)

    @action(detail=True, methods=['get', 'post'], parser_classes=[MultiPartParser, FormParser])
    def attachments(self, request, pk=None):
        item = self.get_object()
        if request.method == 'GET':
            rows = Attachment.objects.filter(request=item)
            orders = [order.pk for order in RequestListSerializer(
                context=self.get_serializer_context()).visible_work_orders(item)]
            rows = (rows | Attachment.objects.filter(work_order_id__in=orders)).select_related('uploaded_by')
            return Response(AttachmentSerializer(rows, many=True).data)

        uploaded_file = request.FILES.get('file')
        if uploaded_file is None:
            raise ValidationError({'file': ['Select a photo to upload.']})
        file_type = validate_photo(uploaded_file)
        with transaction.atomic():
            attachment = Attachment.objects.create(
                **self.attachment_target(services.lock_request(item.pk)),
                uploaded_by=request.user,
                file_name=clean_file_name(uploaded_file.name),
                file_path=uploaded_file,
                file_type=file_type,
                file_size=uploaded_file.size,
            )
        return Response(AttachmentSerializer(attachment).data, status=status.HTTP_201_CREATED)

    def attachment_target(self, item):
        """Students add photos to the request; technicians add evidence to their work order."""
        user = self.request.user
        if user.is_administrator:
            raise PermissionDenied('Only the student or the assigned technician can upload photos.')
        if user.is_student:
            if item.status not in (RequestStatus.PENDING, RequestStatus.REOPENED):
                raise ConflictError('Photos can only be added while the request is pending or reopened.')
            target = {'request': item}
        else:
            order = item.work_orders.filter(technician=user, status='in_progress').first()
            if order is None:
                raise ConflictError('Repair evidence can only be added while the repair is in progress.')
            target = {'work_order': order}
        if Attachment.objects.filter(**target).count() >= settings.MAX_ATTACHMENTS_PER_RECORD:
            raise ConflictError(f'No more than {settings.MAX_ATTACHMENTS_PER_RECORD} photos are allowed.')
        return target


class AttachmentViewSet(GenericViewSet):
    """Private file access. Anyone who cannot see the parent record receives 404."""

    lookup_value_regex = r'\d{1,18}'
    queryset = Attachment.objects.select_related('request', 'work_order__request')

    def get_object(self):
        attachment = get_object_or_404(self.get_queryset(), pk=self.kwargs['pk'])
        user = self.request.user
        if not MaintenanceRequest.objects.visible_to(user).filter(pk=attachment.parent_request.pk).exists():
            raise NotFound()
        order = attachment.work_order
        if order and not user.is_administrator:
            if order.status == 'reassigned' or (user.is_technician and order.technician_id != user.pk):
                raise NotFound()
        return attachment

    def retrieve(self, request, pk=None):
        attachment = self.get_object()
        try:
            stored_file = attachment.file_path.open('rb')
        except FileNotFoundError:
            raise NotFound('The stored file is missing.')
        response = FileResponse(
            stored_file, content_type=attachment.file_type, filename=attachment.file_name
        )
        response['Cache-Control'] = 'private, no-store'
        return response

    def destroy(self, request, pk=None):
        attachment = self.get_object()
        if attachment.uploaded_by_id != request.user.pk:
            raise PermissionDenied('Only the person who uploaded a photo can remove it.')
        with transaction.atomic():
            current = services.lock_request(attachment.parent_request.pk).status
            allowed = (
                [RequestStatus.IN_PROGRESS] if attachment.work_order_id
                else [RequestStatus.PENDING, RequestStatus.REOPENED]
            )
            if current not in allowed:
                raise ConflictError('Photos can no longer be removed from this request.')
            stored_file = attachment.file_path
            attachment.delete()
            # Delete the file only after the database change is final.
            transaction.on_commit(lambda: stored_file.storage.delete(stored_file.name))
        return Response(status=status.HTTP_204_NO_CONTENT)

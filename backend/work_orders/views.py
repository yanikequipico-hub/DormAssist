from django.db.models import Case, IntegerField, Value, When
from rest_framework import mixins, status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.viewsets import GenericViewSet

from accounts.permissions import IsAdministrator, IsTechnician
from maintenance.models import Priority

from . import services
from .models import WorkOrder, WorkOrderStatus
from .serializers import (
    AssignSerializer,
    CompleteSerializer,
    ProgressSerializer,
    ReassignSerializer,
    WorkOrderSerializer,
)


class WorkOrderViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, GenericViewSet):
    """Administrators assign work; technicians carry it out."""

    serializer_class = WorkOrderSerializer
    query_filters = {
        'status': ('status', WorkOrderStatus),
        'priority': ('request__priority', Priority),
        'technician': ('technician_id', int),
        'request': ('request_id', int),
        'building': ('request__room__building_id', int),
    }
    search_fields = [
        '=work_order_id', '=request__request_id', 'request__title', 'technician__full_name',
        'request__room__room_number', 'request__room__building__building_name',
    ]
    ordering_fields = ['work_order_id', 'assigned_at', 'completed_at', 'status', 'priority_rank']

    def get_permissions(self):
        if self.action in ('create', 'reassign'):
            return [IsAdministrator()]
        if self.action in ('partial_update', 'complete'):
            return [IsTechnician()]
        return [IsAuthenticated()]

    def get_queryset(self):
        ranks = [When(request__priority=value, then=Value(rank)) for rank, value in enumerate(Priority.values)]
        return (
            WorkOrder.objects.visible_to(self.request.user)
            .annotate(priority_rank=Case(*ranks, output_field=IntegerField()))
            .select_related(
                'technician', 'assigned_by', 'request__student', 'request__room__building',
                'request__equipment', 'request__category',
            )
            .prefetch_related('attachments__uploaded_by')
        )

    def order_response(self, pk, status_code=status.HTTP_200_OK):
        return Response(self.get_serializer(self.get_queryset().get(pk=pk)).data, status_code)

    def validated(self, serializer_class):
        serializer = serializer_class(data=self.request.data)
        serializer.is_valid(raise_exception=True)
        return serializer.validated_data

    def create(self, request):
        data = self.validated(AssignSerializer)
        order = services.assign_technician(data['request_id'].pk, data['technician_id'], request.user)
        return self.order_response(order.pk, status.HTTP_201_CREATED)

    def partial_update(self, request, pk=None):
        order = self.get_object()
        data = self.validated(ProgressSerializer)
        services.update_progress(
            order.pk, request.user, start='status' in data, repair_notes=data.get('repair_notes')
        )
        return self.order_response(order.pk)

    @action(detail=True, methods=['post'])
    def complete(self, request, pk=None):
        order = self.get_object()
        services.complete_repair(order.pk, request.user, **self.validated(CompleteSerializer))
        return self.order_response(order.pk)

    @action(detail=True, methods=['post'])
    def reassign(self, request, pk=None):
        """Returns the new work order (201); the old one is kept as Reassigned."""
        order = self.get_object()
        data = self.validated(ReassignSerializer)
        new_order = services.reassign_technician(
            order.pk, data['technician_id'], request.user, data.get('reason', '')
        )
        return self.order_response(new_order.pk, status.HTTP_201_CREATED)

from datetime import date

from django.db import transaction
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.viewsets import ModelViewSet

from accounts.permissions import IsAdministrator, IsTechnician
from config.exceptions import ConflictError

from .models import PreventiveMaintenance, PreventiveStatus
from .serializers import CompleteActivitySerializer, PreventiveSerializer
from .services import complete_activity


class PreventiveViewSet(ModelViewSet):
    serializer_class = PreventiveSerializer
    http_method_names = ['get', 'post', 'patch', 'delete', 'head', 'options']
    query_filters = {
        'status': ('status', PreventiveStatus),
        'technician': ('technician_id', int),
        'equipment': ('equipment_id', int),
        'building': ('equipment__room__building_id', int),
        'date_from': ('scheduled_date__gte', date),
        'date_to': ('scheduled_date__lte', date),
    }
    search_fields = [
        'activity_name', 'equipment__equipment_name', 'equipment__asset_code', 'technician__full_name',
        'equipment__room__room_number', 'equipment__room__building__building_name',
    ]
    ordering_fields = ['scheduled_date', 'completed_at', 'activity_name', 'status']

    def get_permissions(self):
        if self.action in ('create', 'partial_update', 'destroy'):
            return [IsAdministrator()]
        if self.action == 'complete':
            return [IsTechnician()]
        return [IsAuthenticated()]

    def get_queryset(self):
        queryset = PreventiveMaintenance.objects.visible_to(self.request.user).select_related(
            'equipment__room__building', 'technician', 'created_by'
        )
        timeframe = self.request.query_params.get('timeframe')
        if self.action != 'list' or not timeframe:
            return queryset
        if timeframe == 'upcoming':
            return queryset.upcoming()
        if timeframe == 'overdue':
            return queryset.overdue()
        raise ValidationError({'timeframe': ['Use upcoming or overdue.']})

    def lock_open_activity(self, pk):
        activity = PreventiveMaintenance.objects.select_for_update().get(pk=pk)
        if activity.status == PreventiveStatus.COMPLETED:
            raise ConflictError('Completed activities are kept as history and cannot be changed.', 'not_editable')
        return activity

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

    @transaction.atomic
    def perform_update(self, serializer):
        self.lock_open_activity(serializer.instance.pk)
        serializer.save()

    @transaction.atomic
    def perform_destroy(self, instance):
        self.lock_open_activity(instance.pk)
        instance.delete()

    @action(detail=True, methods=['post'])
    def complete(self, request, pk=None):
        activity = self.get_object()
        serializer = CompleteActivitySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        _, following = complete_activity(activity.pk, **serializer.validated_data)
        data = self.get_serializer(self.get_queryset().get(pk=activity.pk)).data
        data['next_activity'] = (
            {'schedule_id': following.schedule_id, 'scheduled_date': following.scheduled_date}
            if following else None
        )
        return Response(data)

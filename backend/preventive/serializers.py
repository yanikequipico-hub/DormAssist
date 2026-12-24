from django.utils import timezone
from rest_framework import serializers

from accounts.serializers import PersonSerializer
from facilities.models import Equipment, EquipmentCondition
from facilities.serializers import EquipmentBriefSerializer, RoomBriefSerializer
from work_orders.serializers import TechnicianField

from .models import PreventiveMaintenance, PreventiveStatus


class PreventiveSerializer(serializers.ModelSerializer):
    equipment = EquipmentBriefSerializer(read_only=True)
    equipment_id = serializers.PrimaryKeyRelatedField(source='equipment', queryset=Equipment.objects.all())
    room = RoomBriefSerializer(source='equipment.room', read_only=True)
    technician = PersonSerializer(read_only=True)
    technician_id = TechnicianField(source='technician')
    created_by = serializers.CharField(source='created_by.full_name', read_only=True)
    is_overdue = serializers.BooleanField(read_only=True)

    class Meta:
        model = PreventiveMaintenance
        fields = [
            'schedule_id', 'activity_name', 'description', 'equipment', 'equipment_id', 'room',
            'technician', 'technician_id', 'created_by', 'scheduled_date', 'interval_days', 'status',
            'is_overdue', 'inspection_notes', 'completed_at',
        ]
        read_only_fields = ['schedule_id', 'status', 'inspection_notes', 'completed_at']
        extra_kwargs = {'interval_days': {'min_value': 1, 'max_value': 3650}}
        validators = []  # Duplicate activities are checked in validate().

    def validate_scheduled_date(self, value):
        changed = self.instance is None or self.instance.scheduled_date != value
        if changed and value < timezone.localdate():
            raise serializers.ValidationError('The scheduled date cannot be in the past.')
        return value

    def validate(self, attrs):
        def current(field):
            return attrs.get(field, getattr(self.instance, field, None))

        duplicates = PreventiveMaintenance.objects.filter(
            equipment=current('equipment'),
            activity_name=current('activity_name'),
            scheduled_date=current('scheduled_date'),
            status=PreventiveStatus.SCHEDULED,
        )
        if self.instance:
            duplicates = duplicates.exclude(pk=self.instance.pk)
        if duplicates.exists():
            raise serializers.ValidationError(
                {'scheduled_date': ['This activity is already scheduled for this equipment on that date.']}
            )
        return attrs


class CompleteActivitySerializer(serializers.Serializer):
    inspection_notes = serializers.CharField(min_length=5, max_length=3000)
    equipment_condition = serializers.ChoiceField(choices=EquipmentCondition.choices, required=False)

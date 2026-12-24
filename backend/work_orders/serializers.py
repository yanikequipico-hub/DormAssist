from rest_framework import serializers

from accounts.models import Role, User
from accounts.serializers import PersonSerializer
from facilities.serializers import EquipmentBriefSerializer, RoomBriefSerializer
from maintenance.models import MaintenanceRequest
from maintenance.serializers import AttachmentSerializer

from .models import WorkOrder


class WorkOrderRequestSerializer(serializers.ModelSerializer):
    """The parts of a maintenance request a technician needs on site."""

    student = PersonSerializer(read_only=True)
    room = RoomBriefSerializer(read_only=True)
    equipment = EquipmentBriefSerializer(read_only=True)
    category = serializers.CharField(source='category.category_name', read_only=True)

    class Meta:
        model = MaintenanceRequest
        fields = [
            'request_id', 'title', 'description', 'student', 'room', 'equipment', 'category',
            'safety_hazard', 'severity', 'priority', 'status', 'created_at',
        ]


class WorkOrderSerializer(serializers.ModelSerializer):
    request = WorkOrderRequestSerializer(read_only=True)
    technician = PersonSerializer(read_only=True)
    assigned_by = serializers.CharField(source='assigned_by.full_name', read_only=True)
    attachments = AttachmentSerializer(many=True, read_only=True)

    class Meta:
        model = WorkOrder
        fields = [
            'work_order_id', 'request', 'technician', 'assigned_by', 'repair_notes', 'status',
            'assigned_at', 'started_at', 'completed_at', 'attachments',
        ]


def active_technicians():
    return User.objects.filter(role=Role.TECHNICIAN, is_active=True)


class TechnicianField(serializers.PrimaryKeyRelatedField):
    default_error_messages = {'does_not_exist': 'Select an active technician.'}

    def get_queryset(self):
        return active_technicians()


class AssignSerializer(serializers.Serializer):
    request_id = serializers.PrimaryKeyRelatedField(queryset=MaintenanceRequest.objects.all())
    technician_id = TechnicianField()


class ReassignSerializer(serializers.Serializer):
    technician_id = TechnicianField()
    reason = serializers.CharField(required=False, allow_blank=True, max_length=500)


class ProgressSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=['in_progress'], required=False)
    repair_notes = serializers.CharField(required=False, allow_blank=True, max_length=3000)

    def validate(self, attrs):
        if not attrs:
            raise serializers.ValidationError('Send a status or repair notes to update.')
        return attrs


class CompleteSerializer(serializers.Serializer):
    repair_notes = serializers.CharField(min_length=10, max_length=3000)

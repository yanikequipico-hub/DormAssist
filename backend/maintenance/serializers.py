from rest_framework import serializers

from accounts.serializers import PersonSerializer
from facilities.models import Equipment, Room
from facilities.serializers import EquipmentBriefSerializer, RoomBriefSerializer

from .models import Attachment, Category, MaintenanceRequest, Priority, StatusHistory
from .services import classify_priority


class CategorySerializer(serializers.ModelSerializer):
    request_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = Category
        fields = ['category_id', 'category_name', 'description', 'is_active', 'request_count']
        read_only_fields = ['category_id']
        extra_kwargs = {'category_name': {'validators': []}}

    def validate_category_name(self, value):
        duplicates = Category.objects.filter(category_name__iexact=value)
        if self.instance:
            duplicates = duplicates.exclude(pk=self.instance.pk)
        if duplicates.exists():
            raise serializers.ValidationError('A category with this name already exists.')
        return value

    def to_representation(self, instance):
        data = super().to_representation(instance)
        if not self.context['request'].user.is_administrator:
            data.pop('request_count')
        return data


class CategoryBriefSerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ['category_id', 'category_name']


class StatusHistorySerializer(serializers.ModelSerializer):
    changed_by = serializers.SerializerMethodField()

    class Meta:
        model = StatusHistory
        fields = ['history_id', 'old_status', 'new_status', 'remarks', 'changed_at', 'changed_by']

    def get_changed_by(self, obj):
        return {'full_name': obj.changed_by.full_name, 'role': obj.changed_by.role}


class AttachmentSerializer(serializers.ModelSerializer):
    uploaded_by = serializers.CharField(source='uploaded_by.full_name', read_only=True)
    uploaded_by_id = serializers.IntegerField(read_only=True)

    class Meta:
        model = Attachment
        # file_path is not exposed: files are only available through the protected endpoint.
        fields = [
            'attachment_id', 'request_id', 'work_order_id', 'uploaded_by', 'uploaded_by_id',
            'file_name', 'file_type', 'file_size', 'uploaded_at',
        ]


class RequestListSerializer(serializers.ModelSerializer):
    student = PersonSerializer(read_only=True)
    room = RoomBriefSerializer(read_only=True)
    category = CategoryBriefSerializer(read_only=True)
    equipment = EquipmentBriefSerializer(read_only=True)
    technician = serializers.SerializerMethodField()

    class Meta:
        model = MaintenanceRequest
        fields = [
            'request_id', 'title', 'student', 'room', 'category', 'equipment', 'safety_hazard',
            'severity', 'priority', 'status', 'technician', 'created_at', 'updated_at', 'closed_at',
        ]

    def visible_work_orders(self, obj):
        """Technicians only see their own work orders; replaced ones are for administrators."""
        user = self.context['request'].user
        orders = list(obj.work_orders.all())
        if user.is_administrator:
            return orders
        orders = [order for order in orders if order.status != 'reassigned']
        if user.is_technician:
            orders = [order for order in orders if order.technician_id == user.pk]
        return orders

    def get_technician(self, obj):
        """The most recent technician; work orders are sorted newest first."""
        for order in self.visible_work_orders(obj):
            if order.status != 'reassigned':
                return PersonSerializer(order.technician).data
        return None


class RequestDetailSerializer(RequestListSerializer):
    calculated_priority = serializers.SerializerMethodField()
    work_orders = serializers.SerializerMethodField()
    attachments = serializers.SerializerMethodField()
    history = StatusHistorySerializer(source='status_history', many=True, read_only=True)
    feedback = serializers.SerializerMethodField()

    class Meta(RequestListSerializer.Meta):
        fields = RequestListSerializer.Meta.fields + [
            'description', 'calculated_priority', 'work_orders', 'attachments', 'history', 'feedback',
        ]

    def get_calculated_priority(self, obj):
        return classify_priority(obj.severity, obj.safety_hazard)

    def get_work_orders(self, obj):
        return [
            {
                'work_order_id': order.work_order_id,
                'technician': PersonSerializer(order.technician).data,
                'status': order.status,
                'repair_notes': order.repair_notes,
                'assigned_at': order.assigned_at,
                'started_at': order.started_at,
                'completed_at': order.completed_at,
                'attachments': AttachmentSerializer(order.attachments.all(), many=True).data,
            }
            for order in self.visible_work_orders(obj)
        ]

    def get_attachments(self, obj):
        return AttachmentSerializer(obj.attachments.all(), many=True).data

    def get_feedback(self, obj):
        feedback = getattr(obj, 'feedback', None)
        # Same rule as /feedback/: technicians do not see student ratings.
        if feedback is None or self.context['request'].user.is_technician:
            return None
        return {'rating': feedback.rating, 'comment': feedback.comment, 'created_at': feedback.created_at}


class RequestWriteSerializer(serializers.ModelSerializer):
    """Fields a student may supply. Owner, priority and status are set by the server."""

    room_id = serializers.PrimaryKeyRelatedField(source='room', queryset=Room.objects.all())
    category_id = serializers.PrimaryKeyRelatedField(source='category', queryset=Category.objects.all())
    equipment_id = serializers.PrimaryKeyRelatedField(
        source='equipment', queryset=Equipment.objects.all(), allow_null=True, required=False
    )

    class Meta:
        model = MaintenanceRequest
        fields = [
            'room_id', 'category_id', 'equipment_id', 'title', 'description', 'severity', 'safety_hazard',
        ]
        extra_kwargs = {
            'title': {'min_length': 5},
            'description': {'min_length': 10, 'max_length': 2000},
        }

    def validate(self, attrs):
        current = self.instance
        category = attrs.get('category')
        if category and not category.is_active and (current is None or current.category_id != category.pk):
            raise serializers.ValidationError({'category_id': ['This category is no longer available.']})

        room = attrs.get('room', getattr(current, 'room', None))
        equipment = attrs.get('equipment', getattr(current, 'equipment', None))
        # Only re-check when the location or equipment changes: equipment may have
        # been relocated since the report, and the reported room must be kept.
        changed = current is None or room != current.room or equipment != current.equipment
        if equipment and changed and equipment.room_id != room.pk:
            raise serializers.ValidationError(
                {'equipment_id': ['The selected equipment is not in the selected room.']}
            )
        return attrs


class PriorityOverrideSerializer(serializers.Serializer):
    priority = serializers.ChoiceField(choices=Priority.choices)


class CancelSerializer(serializers.Serializer):
    remarks = serializers.CharField(required=False, allow_blank=True, max_length=500)

    def validate(self, attrs):
        if self.context['request'].user.is_administrator and not attrs.get('remarks'):
            raise serializers.ValidationError({'remarks': ['Give the student a reason for the cancellation.']})
        return attrs


class VerifySerializer(serializers.Serializer):
    confirmed = serializers.BooleanField()
    reason = serializers.CharField(required=False, allow_blank=True, max_length=1000)

    def validate(self, attrs):
        if not attrs['confirmed'] and len(attrs.get('reason', '')) < 5:
            raise serializers.ValidationError(
                {'reason': ['Explain what is still wrong (at least 5 characters).']}
            )
        return attrs

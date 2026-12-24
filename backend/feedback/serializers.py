from rest_framework import serializers

from .models import Feedback


class FeedbackSerializer(serializers.ModelSerializer):
    request = serializers.SerializerMethodField()

    class Meta:
        model = Feedback
        fields = ['feedback_id', 'request', 'rating', 'comment', 'created_at']
        read_only_fields = ['feedback_id', 'created_at']
        extra_kwargs = {
            'rating': {'min_value': 1, 'max_value': 5},
            'comment': {'max_length': 1000},
        }

    def get_request(self, obj):
        item = obj.request
        order = next((o for o in item.work_orders.all() if o.status == 'completed'), None)
        return {
            'request_id': item.request_id,
            'title': item.title,
            'student': item.student.full_name,
            'category': item.category.category_name,
            'location': f'{item.room.building.building_name}, Room {item.room.room_number}',
            'technician': order.technician.full_name if order else None,
        }

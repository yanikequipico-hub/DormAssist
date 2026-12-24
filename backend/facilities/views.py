from django.db.models import Count
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.viewsets import ModelViewSet

from accounts.permissions import IsAdministrator, IsAdministratorOrReadOnly

from .models import Building, Equipment, EquipmentCondition, Room
from .serializers import BuildingSerializer, EquipmentSerializer, RoomSerializer


class FacilityViewSet(ModelViewSet):
    """Everyone signed in can read facilities; only administrators can change them.

    Records that are still referenced elsewhere are protected and return 409 on DELETE.
    """

    permission_classes = [IsAdministratorOrReadOnly]
    http_method_names = ['get', 'post', 'patch', 'delete', 'head', 'options']


class BuildingViewSet(FacilityViewSet):
    serializer_class = BuildingSerializer
    search_fields = ['building_name', 'location']
    ordering_fields = ['building_name', 'location', 'total_floors', 'created_at']
    queryset = Building.objects.annotate(
        room_count=Count('rooms', distinct=True),
        equipment_count=Count('rooms__equipment', distinct=True),
    ).order_by('building_name')


class RoomViewSet(FacilityViewSet):
    serializer_class = RoomSerializer
    query_filters = {'building': ('building_id', int), 'floor': ('floor_number', int)}
    search_fields = ['room_number', 'building__building_name', 'description']
    ordering_fields = ['room_number', 'floor_number', 'capacity', 'building__building_name']
    queryset = (
        Room.objects.select_related('building')
        .annotate(equipment_count=Count('equipment'))
        .order_by('building__building_name', 'floor_number', 'room_number')
    )


class EquipmentViewSet(FacilityViewSet):
    serializer_class = EquipmentSerializer
    query_filters = {
        'room': ('room_id', int),
        'building': ('room__building_id', int),
        'condition': ('condition', EquipmentCondition),
    }
    search_fields = ['equipment_name', 'asset_code', 'room__room_number', 'room__building__building_name']
    ordering_fields = ['equipment_name', 'asset_code', 'condition', 'installation_date', 'created_at']
    queryset = Equipment.objects.select_related('room__building')

    @action(detail=True, permission_classes=[IsAdministrator])
    def history(self, request, pk=None):
        """Requests and inspections recorded for one piece of equipment."""
        equipment = self.get_object()
        requests = equipment.maintenance_requests.select_related('room__building', 'category')
        inspections = equipment.preventive_activities.select_related('technician')
        return Response({
            'requests': [
                {
                    'request_id': item.request_id,
                    'title': item.title,
                    'category': item.category.category_name,
                    'location': f'{item.room.building.building_name}, Room {item.room.room_number}',
                    'priority': item.priority,
                    'status': item.status,
                    'created_at': item.created_at,
                    'closed_at': item.closed_at,
                }
                for item in requests
            ],
            'inspections': [
                {
                    'schedule_id': item.schedule_id,
                    'activity_name': item.activity_name,
                    'technician': item.technician.full_name,
                    'scheduled_date': item.scheduled_date,
                    'status': item.status,
                    'inspection_notes': item.inspection_notes,
                    'completed_at': item.completed_at,
                }
                for item in inspections
            ],
        })

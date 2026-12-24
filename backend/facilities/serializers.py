from django.db.models import Max
from django.utils import timezone
from rest_framework import serializers

from .models import Building, Equipment, Room


class BuildingSerializer(serializers.ModelSerializer):
    room_count = serializers.IntegerField(read_only=True, default=0)
    equipment_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = Building
        fields = [
            'building_id', 'building_name', 'location', 'total_floors', 'description',
            'created_at', 'room_count', 'equipment_count',
        ]
        read_only_fields = ['building_id', 'created_at']
        # "validators: []" removes the generated unique check; the validate method gives a clearer message.
        extra_kwargs = {'building_name': {'validators': []}, 'total_floors': {'min_value': 1, 'max_value': 100}}

    def validate_building_name(self, value):
        duplicates = Building.objects.filter(building_name__iexact=value)
        if self.instance:
            duplicates = duplicates.exclude(pk=self.instance.pk)
        if duplicates.exists():
            raise serializers.ValidationError('A building with this name already exists.')
        return value

    def validate_total_floors(self, value):
        if self.instance:
            highest = self.instance.rooms.aggregate(highest=Max('floor_number'))['highest'] or 0
            if value < highest:
                raise serializers.ValidationError(f'This building already has rooms on floor {highest}.')
        return value


class RoomBriefSerializer(serializers.ModelSerializer):
    building_name = serializers.CharField(source='building.building_name', read_only=True)

    class Meta:
        model = Room
        fields = ['room_id', 'room_number', 'floor_number', 'building_id', 'building_name']
        read_only_fields = fields


class RoomSerializer(serializers.ModelSerializer):
    building_id = serializers.PrimaryKeyRelatedField(source='building', queryset=Building.objects.all())
    building_name = serializers.CharField(source='building.building_name', read_only=True)
    equipment_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = Room
        fields = [
            'room_id', 'building_id', 'building_name', 'room_number', 'floor_number',
            'capacity', 'description', 'equipment_count',
        ]
        read_only_fields = ['room_id']
        extra_kwargs = {
            'floor_number': {'min_value': 1, 'max_value': 100},
            'capacity': {'min_value': 0, 'max_value': 50},
        }
        validators = []  # Checked in validate() to give a message on the right field.

    def validate(self, attrs):
        building = attrs.get('building', getattr(self.instance, 'building', None))
        floor = attrs.get('floor_number', getattr(self.instance, 'floor_number', None))
        number = attrs.get('room_number', getattr(self.instance, 'room_number', None))
        if floor > building.total_floors:
            raise serializers.ValidationError(
                {'floor_number': [f'{building.building_name} has only {building.total_floors} floor(s).']}
            )
        duplicates = Room.objects.filter(building=building, room_number=number)
        if self.instance:
            duplicates = duplicates.exclude(pk=self.instance.pk)
        if duplicates.exists():
            raise serializers.ValidationError(
                {'room_number': ['This room number already exists in the selected building.']}
            )
        return attrs


class EquipmentBriefSerializer(serializers.ModelSerializer):
    class Meta:
        model = Equipment
        fields = ['equipment_id', 'equipment_name', 'asset_code', 'condition']
        read_only_fields = fields


class EquipmentSerializer(serializers.ModelSerializer):
    room = RoomBriefSerializer(read_only=True)
    room_id = serializers.PrimaryKeyRelatedField(source='room', queryset=Room.objects.all())

    class Meta:
        model = Equipment
        fields = [
            'equipment_id', 'equipment_name', 'asset_code', 'room', 'room_id',
            'installation_date', 'condition', 'description', 'created_at',
        ]
        read_only_fields = ['equipment_id', 'created_at']
        extra_kwargs = {'asset_code': {'validators': []}}

    def validate_asset_code(self, value):
        value = value.upper()
        duplicates = Equipment.objects.filter(asset_code=value)
        if self.instance:
            duplicates = duplicates.exclude(pk=self.instance.pk)
        if duplicates.exists():
            raise serializers.ValidationError('This asset code is already registered.')
        return value

    def validate_installation_date(self, value):
        if value and value > timezone.localdate():
            raise serializers.ValidationError('The installation date cannot be in the future.')
        return value

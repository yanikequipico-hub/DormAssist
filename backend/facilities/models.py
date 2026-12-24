from django.db import models
from django.db.models import Q
from django.utils import timezone


class Building(models.Model):
    building_id = models.BigAutoField(primary_key=True)
    building_name = models.CharField(max_length=100, unique=True)
    location = models.CharField(max_length=150)
    total_floors = models.PositiveSmallIntegerField()
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        db_table = 'buildings'
        ordering = ['building_name']
        constraints = [
            models.CheckConstraint(condition=Q(total_floors__gte=1), name='ck_building_floors_positive'),
        ]

    def __str__(self):
        return self.building_name


class Room(models.Model):
    room_id = models.BigAutoField(primary_key=True)
    building = models.ForeignKey(Building, on_delete=models.PROTECT, related_name='rooms')
    room_number = models.CharField(max_length=20)
    floor_number = models.PositiveSmallIntegerField()
    # Zero is allowed for shared spaces such as laundry rooms.
    capacity = models.PositiveSmallIntegerField(default=4)
    description = models.TextField(blank=True)

    class Meta:
        db_table = 'rooms'
        ordering = ['building__building_name', 'floor_number', 'room_number']
        constraints = [
            models.UniqueConstraint(fields=['building', 'room_number'], name='uq_room_number_per_building'),
            models.CheckConstraint(condition=Q(floor_number__gte=1), name='ck_room_floor_positive'),
        ]

    def __str__(self):
        return f'{self.building} {self.room_number}'


class EquipmentCondition(models.TextChoices):
    OPERATIONAL = 'operational', 'Operational'
    NEEDS_MAINTENANCE = 'needs_maintenance', 'Needs Maintenance'
    UNDER_REPAIR = 'under_repair', 'Under Repair'
    OUT_OF_SERVICE = 'out_of_service', 'Out of Service'


class Equipment(models.Model):
    equipment_id = models.BigAutoField(primary_key=True)
    room = models.ForeignKey(Room, on_delete=models.PROTECT, related_name='equipment')
    equipment_name = models.CharField(max_length=100)
    asset_code = models.CharField(max_length=40, unique=True)
    installation_date = models.DateField(null=True, blank=True)
    condition = models.CharField(
        max_length=20, choices=EquipmentCondition.choices, default=EquipmentCondition.OPERATIONAL
    )
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        db_table = 'equipment'
        ordering = ['equipment_name', 'asset_code']
        indexes = [models.Index(fields=['condition'], name='idx_equipment_condition')]
        constraints = [
            models.CheckConstraint(
                condition=Q(condition__in=EquipmentCondition.values), name='ck_equipment_condition_valid'
            ),
        ]

    def __str__(self):
        return f'{self.equipment_name} [{self.asset_code}]'

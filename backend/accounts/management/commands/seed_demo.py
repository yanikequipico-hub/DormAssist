"""Create fictional demonstration data: python manage.py seed_demo

The command can be run repeatedly. Existing records are recognised by their
natural keys (email, asset code, request title...) and are left unchanged.
"""
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import Role, User
from facilities.models import Building, Equipment, Room
from feedback.models import Feedback
from maintenance.models import Category, MaintenanceRequest, RequestStatus, StatusHistory
from maintenance.services import classify_priority
from preventive.models import PreventiveMaintenance
from work_orders.models import WorkOrder

ADMIN = ('Helen Carter', 'admin@dormassist.test', '+86 555 0100', 'Admin#Dorm26')
TECHNICIAN_PASSWORD = 'Tech#Dorm26'
TECHNICIANS = [
    ('Marcus Reed', 'marcus.reed@dormassist.test', '+86 555 0111'),
    ('Lin Tao', 'lin.tao@dormassist.test', '+86 555 0112'),
    ('Samuel Okoro', 'samuel.okoro@dormassist.test', '+86 555 0113'),
]
STUDENT_PASSWORD = 'Student#Dorm26'
STUDENTS = [
    ('Amelia Stone', 'amelia.stone@dormassist.test', 'DEMO-1001', '+86 555 0121', ('Maple Hall', '204')),
    ('Daniel Cruz', 'daniel.cruz@dormassist.test', 'DEMO-1002', '+86 555 0122', ('Maple Hall', '305')),
    ('Priya Nair', 'priya.nair@dormassist.test', 'DEMO-1003', '+86 555 0123', ('Cedar House', '112')),
    ('Jonas Weber', 'jonas.weber@dormassist.test', 'DEMO-1004', '+86 555 0124', ('Cedar House', '215')),
    ('Chloe Martin', 'chloe.martin@dormassist.test', 'DEMO-1005', '+86 555 0125', ('Willow Court', '103')),
]

# name, location, floors, description, [(room number, floor, capacity, description)]
BUILDINGS = [
    ('Maple Hall', 'North Campus, 12 College Road', 6, 'Undergraduate residence with shared kitchens.', [
        ('101', 1, 0, 'Ground floor laundry room'), ('204', 2, 4, ''), ('206', 2, 4, ''),
        ('305', 3, 4, ''), ('308', 3, 4, ''), ('410', 4, 0, 'Study lounge'),
    ]),
    ('Cedar House', 'South Campus, 3 Lakeside Avenue', 5, 'Undergraduate residence beside the library.', [
        ('100', 1, 0, 'Main lobby'), ('112', 1, 2, ''), ('215', 2, 4, ''), ('218', 2, 4, ''), ('320', 3, 4, ''),
    ]),
    ('Willow Court', 'East Campus, 27 Garden Street', 4, 'Postgraduate and exchange student residence.', [
        ('103', 1, 2, ''), ('107', 1, 2, ''), ('202', 2, 2, ''), ('301', 3, 0, 'Shared kitchen'),
    ]),
]

# asset code, name, building, room, installed (days ago), condition
EQUIPMENT = [
    ('MH-WM-001', 'Washing Machine', 'Maple Hall', '101', 900, 'operational'),
    ('MH-WM-002', 'Washing Machine', 'Maple Hall', '101', 900, 'needs_maintenance'),
    ('MH-DR-001', 'Tumble Dryer', 'Maple Hall', '101', 640, 'operational'),
    ('MH-AC-204', 'Air Conditioner', 'Maple Hall', '204', 1200, 'under_repair'),
    ('MH-AC-305', 'Air Conditioner', 'Maple Hall', '305', 1180, 'operational'),
    ('MH-WH-308', 'Water Heater', 'Maple Hall', '308', 1500, 'operational'),
    ('MH-AP-410', 'Wi-Fi Access Point', 'Maple Hall', '410', 420, 'operational'),
    ('CH-FA-100', 'Fire Alarm Panel', 'Cedar House', '100', 1900, 'operational'),
    ('CH-EL-100', 'Passenger Elevator', 'Cedar House', '100', 2600, 'operational'),
    ('CH-AC-112', 'Air Conditioner', 'Cedar House', '112', 800, 'operational'),
    ('CH-WH-215', 'Water Heater', 'Cedar House', '215', 1350, 'needs_maintenance'),
    ('CH-AC-320', 'Air Conditioner', 'Cedar House', '320', 2300, 'out_of_service'),
    ('WC-AC-103', 'Air Conditioner', 'Willow Court', '103', 510, 'operational'),
    ('WC-RF-301', 'Refrigerator', 'Willow Court', '301', 730, 'operational'),
    ('WC-HO-301', 'Extractor Hood', 'Willow Court', '301', 730, 'operational'),
]

S = RequestStatus
# student index, building, room, category, asset code, title, description, severity, hazard,
# created (days ago), final status, technician index, repair notes, (rating, comment)
REQUESTS = [
    (0, 'Maple Hall', '204', 'Air Conditioning', 'MH-AC-204', 'Air conditioner not cooling',
     'The unit runs but only blows warm air. The filter light has been blinking since the weekend.',
     'high', False, 3, S.IN_PROGRESS, 0, 'Compressor starts normally. Checking refrigerant pressure.', None),
    (0, 'Maple Hall', '204', 'Electrical', None, 'Desk lamp socket sparks when used',
     'The socket beside the left desk sparked twice when I plugged in a charger. We have stopped using it.',
     'high', True, 1, S.ASSIGNED, 1, '', None),
    (0, 'Maple Hall', '204', 'Furniture', None, 'Wardrobe door hinge is loose',
     'The upper hinge has come out of the panel and the door hangs at an angle.',
     'low', False, 5, S.AWAITING_VERIFICATION, 2, 'Refitted the hinge with longer screws and aligned the door.', None),
    (0, 'Maple Hall', '204', 'Doors and Windows', None, 'Window does not close fully',
     'The sliding window stops about two centimetres before the frame and rain comes in.',
     'medium', False, 34, S.CLOSED, 2, 'Cleaned the track and replaced one worn roller.',
     (5, 'Fixed the next day and the technician cleaned up afterwards.')),
    (0, 'Maple Hall', '204', 'Internet and Network', None, 'Wall network port has no signal',
     'The right-hand network port gives no connection. The left port works with the same cable.',
     'medium', False, 71, S.CLOSED, 1, 'Re-terminated the wall port and tested the link.',
     (4, 'Works well now, it took two visits to find the cause.')),
    (1, 'Maple Hall', '305', 'Plumbing', None, 'Bathroom sink drains slowly',
     'Water stays in the sink for several minutes after washing hands.',
     'medium', False, 0, S.PENDING, None, '', None),
    (1, 'Maple Hall', '101', 'Other', 'MH-WM-002', 'Washing machine leaves clothes soaked',
     'The second washing machine finishes without spinning, so clothes come out full of water.',
     'medium', False, 2, S.PENDING, None, '', None),
    (1, 'Maple Hall', '305', 'Electrical', None, 'Ceiling light flickers',
     'The main ceiling light flickers for around ten minutes after it is switched on.',
     'medium', False, 9, S.REOPENED, 1, 'Replaced the fluorescent tube.', None),
    (1, 'Maple Hall', '305', 'Furniture', None, 'Broken desk chair',
     'One leg of the desk chair has cracked and it is not stable.',
     'low', False, 48, S.CLOSED, 2, 'Replaced the chair from storage.', (5, 'Quick replacement, thank you.')),
    (1, 'Maple Hall', '305', 'Air Conditioning', 'MH-AC-305', 'Air conditioner drips onto the floor',
     'Water drips from the front of the unit whenever it has been on for more than an hour.',
     'high', False, 96, S.CLOSED, 0, 'Cleared a blocked condensate drain and tested for two hours.',
     (4, 'No more dripping.')),
    (2, 'Cedar House', '112', 'Plumbing', None, 'Shower head leaks constantly',
     'The shower keeps running slowly even when the tap is closed tightly.',
     'medium', False, 4, S.IN_PROGRESS, 0, 'Valve cartridge is worn. Replacement part collected.', None),
    (2, 'Cedar House', '112', 'Doors and Windows', None, 'Room key turns but does not lock',
     'The key turns fully but the bolt does not move, so the room cannot be locked at night.',
     'high', False, 6, S.AWAITING_VERIFICATION, 1, 'Installed a new lock cylinder and issued two keys.', None),
    (2, 'Cedar House', '112', 'Building Maintenance', None, 'Damp patch on the ceiling',
     'A brown patch near the window has grown to around forty centimetres wide.',
     'medium', False, 57, S.CLOSED, 0, 'Repaired a leaking joint in the room above and repainted the ceiling.',
     (3, 'The repair is good, but it took a week before someone came.')),
    (2, 'Cedar House', '100', 'Internet and Network', None, 'Weak Wi-Fi signal in the lobby',
     'The connection drops in the seating area next to the entrance.',
     'low', False, 12, S.CANCELLED, None, '', None),
    (3, 'Cedar House', '215', 'Plumbing', 'CH-WH-215', 'No hot water in the evening',
     'Hot water stops completely after about 9 pm and returns in the morning.',
     'high', False, 1, S.PENDING, None, '', None),
    (3, 'Cedar House', '215', 'Electrical', None, 'Exposed wire behind the desk',
     'The cable cover has fallen off and bare copper is visible at floor level.',
     'medium', True, 0, S.PENDING, None, '', None),
    (3, 'Cedar House', '215', 'Furniture', None, 'Bed frame squeaks loudly',
     'The upper bunk squeaks with every movement and wakes the other residents.',
     'low', False, 20, S.CLOSED, 2, 'Tightened all frame bolts and added felt pads.', (4, 'Much quieter now.')),
    (3, 'Cedar House', '215', 'Internet and Network', None, 'No internet on all wall ports',
     'None of the ports in the room have worked since Monday morning.',
     'high', False, 122, S.CLOSED, 1, 'Restored a failed switch port in the floor cabinet.',
     (5, 'Solved within a few hours.')),
    (4, 'Willow Court', '103', 'Air Conditioning', 'WC-AC-103', 'Air conditioner is very noisy',
     'A loud rattling noise starts a few minutes after the unit is turned on.',
     'medium', False, 2, S.ASSIGNED, 0, '', None),
    (4, 'Willow Court', '301', 'Other', 'WC-RF-301', 'Kitchen refrigerator is not cold enough',
     'Milk goes sour within a day. The display shows ten degrees.',
     'medium', False, 27, S.CLOSED, 0, 'Replaced the door seal. Temperature is steady at four degrees.',
     (5, 'Cold again and no more wasted food.')),
    (4, 'Willow Court', '103', 'Doors and Windows', None, 'Mosquito screen is torn',
     'There is a hole of about ten centimetres in the lower corner of the window screen.',
     'low', False, 83, S.CLOSED, 2, 'Fitted a new screen mesh.', None),
    (4, 'Willow Court', '103', 'Plumbing', None, 'Toilet keeps running after flushing',
     'Water continues to run into the bowl for several minutes after each flush.',
     'medium', False, 139, S.CLOSED, 0, 'Replaced the flush valve seal.', (4, '')),
]

# asset code, technician index, activity, description, due in (days), interval, inspection notes if completed
PREVENTIVE = [
    ('CH-FA-100', 1, 'Fire alarm panel test', 'Test all zones, the sounders and the backup battery.', 5, 30, None),
    ('CH-FA-100', 1, 'Fire alarm panel test', 'Test all zones, the sounders and the backup battery.', -25, 30,
     'All eight zones responded. Battery at 13.4 V.'),
    ('CH-EL-100', 2, 'Elevator safety inspection', 'Check door sensors, the emergency phone and levelling.', 12, 90, None),
    ('MH-AC-305', 0, 'Air conditioner filter cleaning', 'Remove, wash and refit the filters.', -4, 60, None),
    ('WC-AC-103', 0, 'Air conditioner filter cleaning', 'Remove, wash and refit the filters.', 3, 60, None),
    ('WC-HO-301', 2, 'Extractor hood degreasing', 'Clean the grease filters and check the fan.', -2, 45, None),
    ('MH-WM-001', 2, 'Washing machine service', 'Clean the lint trap, check hoses and run a test cycle.', 18, 120, None),
    ('MH-WH-308', 0, 'Water heater safety check', 'Test the pressure relief valve and the thermostat.', -40, None,
     'Relief valve operates correctly. Thermostat set to 55 degrees.'),
    ('MH-AP-410', 1, 'Access point firmware and signal check', 'Measure coverage and update the firmware.', 26, None, None),
]


class Command(BaseCommand):
    help = 'Create fictional demonstration data. Safe to run repeatedly.'

    @transaction.atomic
    def handle(self, *args, **options):
        self.now = timezone.now()
        self.create_facilities()
        self.create_users()
        created = sum(self.create_request(*row) for row in REQUESTS)
        # Activities that existed before this run are never added again, even if
        # they were completed or moved to another date in the meantime.
        self.known_activities = set(PreventiveMaintenance.objects.values_list('equipment_id', 'activity_name'))
        scheduled = sum(self.create_activity(*row) for row in PREVENTIVE)
        self.stdout.write(self.style.SUCCESS(
            f'Demonstration data is ready. Added {created} request(s) and {scheduled} preventive activity(ies).'
        ))

    def create_facilities(self):
        for name, location, floors, description, rooms in BUILDINGS:
            building, _ = Building.objects.get_or_create(
                building_name=name,
                defaults={'location': location, 'total_floors': floors, 'description': description},
            )
            for number, floor, capacity, note in rooms:
                Room.objects.get_or_create(
                    building=building, room_number=number,
                    defaults={'floor_number': floor, 'capacity': capacity, 'description': note},
                )
        for code, name, building, room, age, condition in EQUIPMENT:
            if not Equipment.objects.filter(asset_code=code).exists():
                Equipment.objects.create(
                    asset_code=code, equipment_name=name, room=self.room(building, room), condition=condition,
                    installation_date=timezone.localdate() - timedelta(days=age),
                )

    def room(self, building, number):
        return Room.objects.get(building__building_name=building, room_number=number)

    def user(self, email, password, **fields):
        existing = User.objects.filter(email=email).first()
        return existing or User.objects.create_user(email, password, **fields)

    def create_users(self):
        name, email, phone, password = ADMIN
        self.admin = self.user(email, password, full_name=name, phone=phone, role=Role.ADMINISTRATOR)
        self.technicians = [
            self.user(email, TECHNICIAN_PASSWORD, full_name=name, phone=phone, role=Role.TECHNICIAN)
            for name, email, phone in TECHNICIANS
        ]
        self.students = [
            self.user(
                email, STUDENT_PASSWORD, full_name=name, phone=phone, student_id=number,
                role=Role.STUDENT, room=self.room(*room),
            )
            for name, email, number, phone, room in STUDENTS
        ]

    def create_request(self, student_index, building, room, category, asset, title, description, severity,
                       hazard, days_ago, final, technician_index, notes, rating):
        student = self.students[student_index]
        if MaintenanceRequest.objects.filter(student=student, title=title).exists():
            return 0

        created = self.now - timedelta(days=days_ago, hours=3 + student_index)
        # Work out the steps this request went through, with believable times.
        technician = self.technicians[technician_index] if technician_index is not None else None
        steps = [('', S.PENDING, student, 'Request submitted.', created)]
        if final == S.CANCELLED:
            steps.append((S.PENDING, S.CANCELLED, student, 'The signal is fine again.', created + timedelta(hours=5)))
        elif technician:
            slow = timedelta(hours=(days_ago % 5) * 9)
            assigned = created + timedelta(hours=1, minutes=30)
            started = assigned + timedelta(minutes=45) + (slow if final == S.CLOSED else timedelta())
            completed = started + timedelta(hours=2, minutes=10)
            verified = completed + timedelta(hours=6)
            path = [
                (S.PENDING, S.ASSIGNED, self.admin, f'Assigned to {technician.full_name}.', assigned),
                (S.ASSIGNED, S.IN_PROGRESS, technician, 'Repair started.', started),
                (S.IN_PROGRESS, S.AWAITING_VERIFICATION, technician,
                 'Repair completed. Waiting for the student to verify.', completed),
            ]
            if final == S.CLOSED:
                path.append((S.AWAITING_VERIFICATION, S.CLOSED, student, 'Repair confirmed by student.', verified))
            elif final == S.REOPENED:
                path.append((S.AWAITING_VERIFICATION, S.REOPENED, student,
                             'The light still flickers every evening with the new tube.', verified))
            length = {S.ASSIGNED: 1, S.IN_PROGRESS: 2, S.AWAITING_VERIFICATION: 3}.get(final, 4)
            steps += path[:length]

        last_change = steps[-1][4]
        item = MaintenanceRequest.objects.create(
            student=student, room=self.room(building, room),
            category=Category.objects.get(category_name=category),
            equipment=Equipment.objects.get(asset_code=asset) if asset else None,
            title=title, description=description, severity=severity, safety_hazard=hazard,
            priority=classify_priority(severity, hazard), status=final, created_at=created,
            closed_at=last_change if final == S.CLOSED else None,
        )
        # update() skips auto_now, so the demonstration date is kept.
        MaintenanceRequest.objects.filter(pk=item.pk).update(updated_at=last_change)
        for old, new, user, remarks, when in steps:
            StatusHistory.objects.create(
                request=item, old_status=old, new_status=new, changed_by=user, remarks=remarks, changed_at=when
            )
        if technician:
            done = final in (S.AWAITING_VERIFICATION, S.CLOSED, S.REOPENED)
            WorkOrder.objects.create(
                request=item, technician=technician, assigned_by=self.admin, repair_notes=notes,
                status='completed' if done else final,
                assigned_at=assigned,
                started_at=started if final != S.ASSIGNED else None,
                completed_at=completed if done else None,
            )
        if rating:
            Feedback.objects.create(
                request=item, rating=rating[0], comment=rating[1], created_at=last_change + timedelta(minutes=5)
            )
        return 1

    def create_activity(self, asset, technician_index, name, description, due, interval, notes):
        equipment = Equipment.objects.get(asset_code=asset)
        if (equipment.pk, name) in self.known_activities:
            return 0
        status = 'completed' if notes else 'scheduled'
        PreventiveMaintenance.objects.create(
            equipment=equipment, technician=self.technicians[technician_index], created_by=self.admin,
            activity_name=name, description=description, interval_days=interval, status=status,
            scheduled_date=timezone.localdate() + timedelta(days=due), inspection_notes=notes or '',
            completed_at=self.now + timedelta(days=due) if notes else None,
        )
        return 1

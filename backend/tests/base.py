"""Shared setup: a small facility and one user per role."""
import io
import shutil
import tempfile

from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from PIL import Image
from rest_framework.test import APITestCase

from accounts.models import Role, User
from facilities.models import Building, Equipment, Room
from maintenance.models import Category

PASSWORD = 'Correct-Horse-9'


def photo(name='photo.jpg', image_format='JPEG', size=(40, 30)):
    buffer = io.BytesIO()
    Image.new('RGB', size, 'gray').save(buffer, image_format)
    return SimpleUploadedFile(name, buffer.getvalue(), content_type='image/jpeg')


class DormAssistTestCase(APITestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.media_folder = tempfile.mkdtemp()
        cls.media_override = override_settings(MEDIA_ROOT=cls.media_folder)
        cls.media_override.enable()

    @classmethod
    def tearDownClass(cls):
        cls.media_override.disable()
        shutil.rmtree(cls.media_folder, ignore_errors=True)
        super().tearDownClass()

    @classmethod
    def setUpTestData(cls):
        cls.building = Building.objects.create(building_name='Test Hall', location='Campus', total_floors=3)
        cls.room = Room.objects.create(building=cls.building, room_number='101', floor_number=1)
        cls.other_room = Room.objects.create(building=cls.building, room_number='102', floor_number=1)
        cls.equipment = Equipment.objects.create(room=cls.room, equipment_name='Heater', asset_code='T-001')
        cls.category = Category.objects.get(category_name='Electrical')
        cls.admin = User.objects.create_superuser('admin@test.test', PASSWORD, full_name='Ada Admin')
        cls.technician = cls.make_user('tech1@test.test', Role.TECHNICIAN, 'Tom Tech')
        cls.other_technician = cls.make_user('tech2@test.test', Role.TECHNICIAN, 'Tina Tech')
        cls.student = cls.make_user('student1@test.test', Role.STUDENT, 'Sam Student', student_id='T-1')
        cls.other_student = cls.make_user('student2@test.test', Role.STUDENT, 'Sue Student', student_id='T-2')

    @staticmethod
    def make_user(email, role, full_name, **fields):
        return User.objects.create_user(email, PASSWORD, role=role, full_name=full_name, **fields)

    def setUp(self):
        cache.clear()  # Reset the login rate limit between tests.

    def as_user(self, user):
        self.client.force_authenticate(user)
        return self.client

    def sign_out(self):
        self.client = self.client_class()
        return self.client

    # --- Workflow shortcuts, all through the public API -------------------
    def request_data(self, **changes):
        return {
            'room_id': self.room.pk, 'category_id': self.category.pk, 'title': 'Broken socket',
            'description': 'The socket next to the door has no power.', 'severity': 'medium',
            'safety_hazard': False, **changes,
        }

    def submit(self, **changes):
        response = self.as_user(self.student).post('/api/requests/', self.request_data(**changes))
        self.assertEqual(response.status_code, 201, response.data)
        return response.data['request_id']

    def assign(self, request_id, technician=None):
        response = self.as_user(self.admin).post('/api/work-orders/', {
            'request_id': request_id, 'technician_id': (technician or self.technician).pk,
        })
        self.assertEqual(response.status_code, 201, response.data)
        return response.data['work_order_id']

    def start(self, order_id, technician=None):
        response = self.as_user(technician or self.technician).patch(
            f'/api/work-orders/{order_id}/', {'status': 'in_progress'})
        self.assertEqual(response.status_code, 200, response.data)

    def complete(self, order_id):
        response = self.as_user(self.technician).post(
            f'/api/work-orders/{order_id}/complete/', {'repair_notes': 'Replaced the faulty socket.'})
        self.assertEqual(response.status_code, 200, response.data)

    def request_awaiting_verification(self):
        request_id = self.submit()
        order_id = self.assign(request_id)
        self.start(order_id)
        self.complete(order_id)
        return request_id, order_id

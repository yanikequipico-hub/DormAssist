"""Facilities, preventive maintenance, dashboards and the seed command."""
from datetime import timedelta
from io import StringIO

from django.core.management import call_command
from django.utils import timezone

from accounts.models import User
from maintenance.models import MaintenanceRequest, StatusHistory
from preventive.models import PreventiveMaintenance

from .base import DormAssistTestCase


class FacilityTests(DormAssistTestCase):
    def test_building_room_and_equipment_crud(self):
        client = self.as_user(self.admin)
        building = client.post('/api/buildings/', {
            'building_name': 'New Hall', 'location': 'West', 'total_floors': 2})
        self.assertEqual(building.status_code, 201)
        building_url = f"/api/buildings/{building.data['building_id']}/"
        room = client.post('/api/rooms/', {
            'building_id': building.data['building_id'], 'room_number': '201', 'floor_number': 2, 'capacity': 4})
        self.assertEqual(room.status_code, 201)
        equipment = client.post('/api/equipment/', {
            'room_id': room.data['room_id'], 'equipment_name': 'Fan', 'asset_code': 'nh-1'})
        self.assertEqual((equipment.status_code, equipment.data['asset_code']), (201, 'NH-1'))
        equipment_url = f"/api/equipment/{equipment.data['equipment_id']}/"
        self.assertEqual(client.patch(equipment_url, {'condition': 'under_repair'}).status_code, 200)
        self.assertEqual(client.patch(building_url, {'total_floors': 1}).status_code, 400)
        self.assertEqual(client.delete(building_url).status_code, 409)
        self.assertEqual(client.delete(equipment_url).status_code, 204)
        self.assertEqual(client.delete(f"/api/rooms/{room.data['room_id']}/").status_code, 204)
        self.assertEqual(client.delete(building_url).status_code, 204)

    def test_validation_and_unique_rules(self):
        client = self.as_user(self.admin)
        for path, data, field in (
            ('buildings', {'building_name': 'Test Hall', 'location': 'X', 'total_floors': 1}, 'building_name'),
            ('rooms', {'building_id': self.building.pk, 'room_number': '101', 'floor_number': 1}, 'room_number'),
            ('rooms', {'building_id': self.building.pk, 'room_number': '901', 'floor_number': 9}, 'floor_number'),
            ('equipment', {'room_id': self.room.pk, 'equipment_name': 'X', 'asset_code': 't-001'}, 'asset_code'),
            ('categories', {'category_name': 'electrical'}, 'category_name'),
        ):
            response = client.post(f'/api/{path}/', data)
            self.assertEqual(response.status_code, 400, path)
            self.assertIn(field, response.data['errors'])

    def test_non_administrators_can_read_but_not_change(self):
        for user in (self.student, self.technician):
            client = self.as_user(user)
            for path in ('buildings', 'rooms', 'equipment', 'categories'):
                self.assertEqual(client.get(f'/api/{path}/').status_code, 200)
                self.assertEqual(client.post(f'/api/{path}/', {}).status_code, 403)
            self.assertEqual(client.delete(f'/api/equipment/{self.equipment.pk}/').status_code, 403)
            self.assertEqual(client.get(f'/api/equipment/{self.equipment.pk}/history/').status_code, 403)

    def test_equipment_history(self):
        self.submit(equipment_id=self.equipment.pk)
        response = self.as_user(self.admin).get(f'/api/equipment/{self.equipment.pk}/history/')
        self.assertEqual(len(response.data['requests']), 1)

    def test_used_category_cannot_be_deleted(self):
        self.submit()
        self.assertEqual(self.as_user(self.admin).delete(f'/api/categories/{self.category.pk}/').status_code, 409)


class PreventiveTests(DormAssistTestCase):
    def schedule(self, **changes):
        return self.as_user(self.admin).post('/api/preventive/', {
            'equipment_id': self.equipment.pk, 'technician_id': self.technician.pk,
            'activity_name': 'Heater check', 'scheduled_date': timezone.localdate().isoformat(),
            'interval_days': 30, **changes,
        })

    def test_recurring_completion_creates_exactly_one_next_activity(self):
        schedule_id = self.schedule().data['schedule_id']
        client = self.as_user(self.technician)
        url = f'/api/preventive/{schedule_id}/complete/'
        data = {'inspection_notes': 'Everything works.', 'equipment_condition': 'needs_maintenance'}
        response = client.post(url, data)
        self.assertEqual((response.status_code, response.data['status']), (200, 'completed'))
        self.assertEqual(response.data['next_activity']['scheduled_date'], timezone.localdate() + timedelta(days=30))
        self.assertEqual(client.post(url, data).status_code, 409)
        self.assertEqual(PreventiveMaintenance.objects.count(), 2)
        self.equipment.refresh_from_db()
        self.assertEqual(self.equipment.condition, 'needs_maintenance')
        # Completed history is read-only, even for administrators.
        client = self.as_user(self.admin)
        self.assertEqual(client.patch(f'/api/preventive/{schedule_id}/', {'activity_name': 'X'}).status_code, 409)
        self.assertEqual(client.delete(f'/api/preventive/{schedule_id}/').status_code, 409)

    def test_one_off_activity_does_not_repeat(self):
        schedule_id = self.schedule(interval_days=None).data['schedule_id']
        response = self.as_user(self.technician).post(
            f'/api/preventive/{schedule_id}/complete/', {'inspection_notes': 'Checked once.'})
        self.assertIsNone(response.data['next_activity'])
        self.assertEqual(PreventiveMaintenance.objects.count(), 1)

    def test_validation(self):
        yesterday = (timezone.localdate() - timedelta(days=1)).isoformat()
        for change, field in (
            ({'interval_days': 0}, 'interval_days'), ({'interval_days': -5}, 'interval_days'),
            ({'scheduled_date': yesterday}, 'scheduled_date'), ({'technician_id': self.student.pk}, 'technician_id'),
        ):
            response = self.schedule(**change)
            self.assertEqual(response.status_code, 400)
            self.assertIn(field, response.data['errors'])
        self.assertEqual(self.schedule().status_code, 201)
        self.assertEqual(self.schedule().status_code, 400)  # Same activity, equipment and date.

    def test_permissions_and_overdue_filter(self):
        schedule_id = self.schedule().data['schedule_id']
        PreventiveMaintenance.objects.filter(pk=schedule_id).update(
            scheduled_date=timezone.localdate() - timedelta(days=3))
        client = self.as_user(self.admin)
        self.assertEqual(client.get('/api/preventive/?timeframe=overdue').data['count'], 1)
        self.assertEqual(client.get('/api/preventive/?timeframe=upcoming').data['count'], 0)
        client = self.as_user(self.other_technician)
        self.assertEqual(client.get('/api/preventive/').data['count'], 0)
        response = client.post(f'/api/preventive/{schedule_id}/complete/', {'inspection_notes': 'Not mine'})
        self.assertEqual(response.status_code, 404)
        self.assertEqual(self.as_user(self.student).get('/api/preventive/').data['count'], 0)


class DashboardTests(DormAssistTestCase):
    def test_dashboards_with_no_data(self):
        self.assertEqual(self.as_user(self.student).get('/api/dashboard/student/').data['counts']['total'], 0)
        self.assertEqual(self.as_user(self.technician).get('/api/dashboard/technician/').data['counts']['assigned'], 0)
        data = self.as_user(self.admin).get('/api/dashboard/admin/').data
        self.assertEqual(data['counts']['total'], 0)
        self.assertIsNone(data['average_resolution_hours'])
        self.assertIsNone(data['satisfaction']['average'])

    def test_dashboard_numbers_match_records(self):
        request_id, _ = self.request_awaiting_verification()
        self.as_user(self.student).post(f'/api/requests/{request_id}/verify/', {'confirmed': True})
        self.client.post(f'/api/requests/{request_id}/feedback/', {'rating': 4})
        self.submit(safety_hazard=True)
        counts = self.client.get('/api/dashboard/student/').data['counts']
        self.assertEqual((counts['total'], counts['pending'], counts['resolved']), (2, 1, 1))
        data = self.as_user(self.admin).get('/api/dashboard/admin/?days=30').data
        self.assertEqual(
            (data['counts']['total'], data['counts']['open'], data['counts']['closed'], data['counts']['urgent']),
            (2, 1, 1, 1))
        self.assertEqual(sum(row['count'] for row in data['by_status']), 2)
        self.assertEqual(sum(row['count'] for row in data['by_month']), 2)
        self.assertEqual(data['satisfaction']['average'], 4)
        self.assertEqual(self.as_user(self.technician).get('/api/dashboard/technician/').data['counts']['completed'], 1)

    def test_dashboards_are_limited_to_their_role(self):
        self.assertEqual(self.as_user(self.student).get('/api/dashboard/admin/').status_code, 403)
        self.assertEqual(self.as_user(self.technician).get('/api/dashboard/student/').status_code, 403)
        self.assertEqual(self.as_user(self.admin).get('/api/dashboard/technician/').status_code, 403)


class SeedCommandTests(DormAssistTestCase):
    def test_seed_is_repeatable(self):
        models = (User, MaintenanceRequest, StatusHistory, PreventiveMaintenance)
        call_command('seed_demo', stdout=StringIO())
        first = [model.objects.count() for model in models]
        call_command('seed_demo', stdout=StringIO())
        self.assertEqual([model.objects.count() for model in models], first)

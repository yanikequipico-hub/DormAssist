from django.core.files.uploadedfile import SimpleUploadedFile

from maintenance.models import Attachment, MaintenanceRequest

from .base import DormAssistTestCase, photo


class RequestTests(DormAssistTestCase):
    def test_new_request_is_pending_with_calculated_priority(self):
        for severity, hazard, expected in (
            ('low', False, 'low'), ('medium', False, 'medium'), ('high', False, 'high'), ('low', True, 'urgent'),
        ):
            item = MaintenanceRequest.objects.get(pk=self.submit(severity=severity, safety_hazard=hazard))
            self.assertEqual((item.status, item.priority), ('pending', expected))

    def test_owner_status_and_priority_from_the_client_are_ignored(self):
        item = MaintenanceRequest.objects.get(pk=self.submit(
            student_id=self.other_student.pk, status='closed', priority='urgent'))
        self.assertEqual((item.student, item.status, item.priority), (self.student, 'pending', 'medium'))

    def test_invalid_requests_are_rejected(self):
        client = self.as_user(self.student)
        for change, field in (
            ({'title': ''}, 'title'), ({'severity': 'extreme'}, 'severity'), ({'room_id': 9999}, 'room_id'),
            ({'room_id': self.other_room.pk, 'equipment_id': self.equipment.pk}, 'equipment_id'),
        ):
            response = client.post('/api/requests/', self.request_data(**change))
            self.assertEqual(response.status_code, 400)
            self.assertIn(field, response.data['errors'])

    def test_inactive_category_cannot_be_used(self):
        self.as_user(self.admin).patch(f'/api/categories/{self.category.pk}/', {'is_active': False})
        response = self.as_user(self.student).post('/api/requests/', self.request_data())
        self.assertIn('category_id', response.data['errors'])

    def test_only_students_submit_requests(self):
        for user in (self.technician, self.admin):
            self.assertEqual(self.as_user(user).post('/api/requests/', self.request_data()).status_code, 403)

    def test_students_cannot_reach_each_others_requests(self):
        request_id = self.submit()
        client = self.as_user(self.other_student)
        url = f'/api/requests/{request_id}/'
        self.assertEqual(client.get('/api/requests/').data['count'], 0)
        self.assertEqual(client.get(url).status_code, 404)
        self.assertEqual(client.patch(url, {'title': 'Changed by me'}).status_code, 404)
        self.assertEqual(client.post(f'{url}cancel/').status_code, 404)
        self.assertEqual(client.post(f'{url}verify/', {'confirmed': True}).status_code, 404)
        self.assertEqual(client.get(f'{url}history/').status_code, 404)
        self.assertEqual(client.get(f'{url}attachments/').status_code, 404)
        self.assertEqual(client.post(f'{url}feedback/', {'rating': 1}).status_code, 404)

    def test_editing_a_pending_request_recalculates_priority(self):
        request_id = self.submit()
        response = self.as_user(self.student).patch(
            f'/api/requests/{request_id}/', {'title': 'Socket is dead', 'severity': 'high'})
        self.assertEqual((response.status_code, response.data['priority']), (200, 'high'))

    def test_assigned_request_cannot_be_edited_or_cancelled_by_student(self):
        request_id = self.submit()
        self.assign(request_id)
        client = self.as_user(self.student)
        self.assertEqual(client.patch(f'/api/requests/{request_id}/', {'title': 'Too late'}).status_code, 409)
        self.assertEqual(client.post(f'/api/requests/{request_id}/cancel/').status_code, 409)

    def test_cancelling_a_pending_request_is_recorded(self):
        request_id = self.submit()
        response = self.as_user(self.student).post(f'/api/requests/{request_id}/cancel/')
        self.assertEqual((response.status_code, response.data['status']), (200, 'cancelled'))
        last = self.client.get(f'/api/requests/{request_id}/history/').data[-1]
        self.assertEqual((last['old_status'], last['new_status']), ('pending', 'cancelled'))

    def test_requests_cannot_be_deleted(self):
        request_id = self.submit()
        self.assertEqual(self.as_user(self.admin).delete(f'/api/requests/{request_id}/').status_code, 405)

    def test_priority_override(self):
        request_id = self.submit()
        url = f'/api/requests/{request_id}/'
        response = self.as_user(self.admin).patch(url, {'priority': 'low'})
        self.assertEqual((response.data['priority'], response.data['calculated_priority']), ('low', 'medium'))
        # A normal edit keeps the override; a newly reported hazard replaces it.
        client = self.as_user(self.student)
        self.assertEqual(client.patch(url, {'severity': 'high'}).data['priority'], 'low')
        self.assertEqual(client.patch(url, {'safety_hazard': True}).data['priority'], 'urgent')

    def test_location_is_kept_when_equipment_moves(self):
        request_id = self.submit(equipment_id=self.equipment.pk)
        self.as_user(self.admin).patch(f'/api/equipment/{self.equipment.pk}/', {'room_id': self.other_room.pk})
        client = self.as_user(self.student)
        response = client.patch(f'/api/requests/{request_id}/', {'title': 'Heater is cold'})
        self.assertEqual((response.status_code, response.data['room']['room_id']), (200, self.room.pk))

    def test_search_filter_sort_and_pagination(self):
        self.submit(title='Alpha problem', severity='low')
        self.submit(title='Beta problem', severity='high')
        self.submit(title='Gamma problem', safety_hazard=True)
        client = self.as_user(self.student)
        self.assertEqual(client.get('/api/requests/?search=beta').data['count'], 1)
        self.assertEqual(client.get('/api/requests/?priority=high,urgent').data['count'], 2)
        titles = [r['title'] for r in client.get('/api/requests/?ordering=-priority_rank').data['results']]
        self.assertEqual(titles, ['Gamma problem', 'Beta problem', 'Alpha problem'])
        page = client.get('/api/requests/?page_size=2')
        self.assertEqual((len(page.data['results']), page.data['count']), (2, 3))
        for query in ('status=lost', 'building=abc', 'created_from=yesterday', 'safety_hazard=maybe'):
            self.assertEqual(client.get(f'/api/requests/?{query}').status_code, 400, query)


class AttachmentTests(DormAssistTestCase):
    def upload(self, request_id, file):
        return self.client.post(f'/api/requests/{request_id}/attachments/', {'file': file}, format='multipart')

    def test_upload_and_private_download(self):
        request_id = self.submit()
        response = self.upload(request_id, photo())
        self.assertEqual(response.status_code, 201)
        url = f"/api/attachments/{response.data['attachment_id']}/"
        download = self.client.get(url)
        self.assertEqual((download.status_code, download['Content-Type']), (200, 'image/jpeg'))
        download.close()
        for user in (self.other_student, self.technician):
            self.assertEqual(self.as_user(user).get(url).status_code, 404)
        self.sign_out()
        self.assertEqual(self.client.get(url).status_code, 401)

    def test_invalid_files_are_rejected(self):
        request_id = self.submit()
        truncated = photo(size=(400, 400)).read()[:900]
        for file in (
            SimpleUploadedFile('fake.jpg', b'<script>alert(1)</script>', content_type='image/jpeg'),
            SimpleUploadedFile('empty.png', b'', content_type='image/png'),
            SimpleUploadedFile('cut.jpg', truncated, content_type='image/jpeg'),
            SimpleUploadedFile('large.jpg', b'0' * (5 * 1024 * 1024 + 1), content_type='image/jpeg'),
            photo('image.gif', 'GIF'),
        ):
            response = self.upload(request_id, file)
            self.assertEqual(response.status_code, 400, file.name)
            self.assertIn('file', response.data['errors'])
        self.assertEqual(Attachment.objects.count(), 0)

    def test_at_most_five_photos(self):
        request_id = self.submit()
        codes = [self.upload(request_id, photo()).status_code for _ in range(6)]
        self.assertEqual(codes, [201] * 5 + [409])

    def test_technician_evidence_belongs_to_the_work_order(self):
        request_id = self.submit()
        order_id = self.assign(request_id)
        self.as_user(self.technician)
        self.assertEqual(self.upload(request_id, photo()).status_code, 409)
        self.start(order_id)
        response = self.upload(request_id, photo('after.png', 'PNG'))
        self.assertEqual(response.status_code, 201)
        self.assertEqual((response.data['request_id'], response.data['work_order_id']), (None, order_id))
        url = f"/api/attachments/{response.data['attachment_id']}/"
        self.assertEqual(self.as_user(self.student).delete(url).status_code, 403)
        self.assertEqual(self.as_user(self.technician).delete(url).status_code, 204)

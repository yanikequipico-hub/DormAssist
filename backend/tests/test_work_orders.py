from maintenance.models import MaintenanceRequest, StatusHistory
from work_orders.models import WorkOrder

from .base import DormAssistTestCase


class WorkOrderTests(DormAssistTestCase):
    def status_of(self, request_id):
        return MaintenanceRequest.objects.get(pk=request_id).status

    def test_complete_workflow_is_recorded(self):
        request_id, _ = self.request_awaiting_verification()
        response = self.as_user(self.student).post(f'/api/requests/{request_id}/verify/', {'confirmed': True})
        self.assertEqual((response.status_code, response.data['status']), (200, 'closed'))
        self.assertIsNotNone(response.data['closed_at'])
        rows = StatusHistory.objects.filter(request_id=request_id).values_list('old_status', 'new_status')
        self.assertEqual(list(rows), [
            ('', 'pending'), ('pending', 'assigned'), ('assigned', 'in_progress'),
            ('in_progress', 'awaiting_verification'), ('awaiting_verification', 'closed'),
        ])

    def test_only_administrators_assign(self):
        request_id = self.submit()
        data = {'request_id': request_id, 'technician_id': self.technician.pk}
        for user in (self.student, self.technician):
            self.assertEqual(self.as_user(user).post('/api/work-orders/', data).status_code, 403)

    def test_duplicate_active_work_order_is_rejected(self):
        request_id = self.submit()
        self.assign(request_id)
        response = self.as_user(self.admin).post(
            '/api/work-orders/', {'request_id': request_id, 'technician_id': self.other_technician.pk})
        self.assertEqual(response.status_code, 409)
        self.assertEqual(WorkOrder.objects.filter(request_id=request_id).count(), 1)

    def test_only_active_technicians_can_be_assigned(self):
        request_id = self.submit()
        self.as_user(self.admin).patch(f'/api/users/{self.other_technician.pk}/', {'is_active': False})
        for user in (self.student, self.other_technician):
            response = self.client.post('/api/work-orders/', {'request_id': request_id, 'technician_id': user.pk})
            self.assertEqual(response.status_code, 400)
        self.assertEqual(self.status_of(request_id), 'pending')

    def test_technician_only_sees_own_work(self):
        request_id = self.submit()
        order_id = self.assign(request_id)
        client = self.as_user(self.other_technician)
        self.assertEqual(client.get('/api/work-orders/').data['count'], 0)
        self.assertEqual(client.get(f'/api/work-orders/{order_id}/').status_code, 404)
        self.assertEqual(client.get(f'/api/requests/{request_id}/').status_code, 404)
        self.assertEqual(client.patch(f'/api/work-orders/{order_id}/', {'status': 'in_progress'}).status_code, 404)
        self.assertEqual(self.as_user(self.student).get(f'/api/work-orders/{order_id}/').status_code, 404)

    def test_progress_updates(self):
        request_id = self.submit()
        order_id = self.assign(request_id)
        url = f'/api/work-orders/{order_id}/'
        client = self.as_user(self.technician)
        self.assertEqual(client.patch(url, {'repair_notes': 'Too early'}).status_code, 409)
        self.assertEqual(client.post(f'{url}complete/', {'repair_notes': 'Not started yet'}).status_code, 409)
        self.start(order_id)
        self.assertEqual(self.status_of(request_id), 'in_progress')
        self.assertEqual(client.patch(url, {'status': 'in_progress'}).status_code, 409)
        self.assertEqual(client.patch(url, {'status': 'completed'}).status_code, 400)
        self.assertEqual(client.patch(url, {'repair_notes': 'Ordered part'}).data['repair_notes'], 'Ordered part')

    def test_completion_requires_notes_and_happens_once(self):
        request_id = self.submit()
        order_id = self.assign(request_id)
        self.start(order_id)
        url = f'/api/work-orders/{order_id}/complete/'
        self.assertEqual(self.client.post(url, {}).status_code, 400)
        self.complete(order_id)
        self.assertEqual(self.status_of(request_id), 'awaiting_verification')
        self.assertEqual(self.client.post(url, {'repair_notes': 'Completing it again.'}).status_code, 409)

    def test_reassignment_keeps_the_old_work_order(self):
        request_id = self.submit()
        order_id = self.assign(request_id)
        self.start(order_id)
        client = self.as_user(self.admin)
        url = f'/api/work-orders/{order_id}/reassign/'
        self.assertEqual(client.post(url, {'technician_id': self.technician.pk}).status_code, 409)
        response = client.post(url, {'technician_id': self.other_technician.pk, 'reason': 'On leave.'})
        self.assertEqual((response.status_code, response.data['status']), (201, 'assigned'))
        self.assertEqual(WorkOrder.objects.get(pk=order_id).status, 'reassigned')
        self.assertEqual(self.status_of(request_id), 'assigned')
        self.assertEqual(self.as_user(self.technician).get(f'/api/requests/{request_id}/').status_code, 404)
        self.assertEqual(self.as_user(self.other_technician).get(f'/api/requests/{request_id}/').status_code, 200)


class VerificationTests(DormAssistTestCase):
    def test_rejection_needs_a_reason_and_reopens(self):
        request_id, _ = self.request_awaiting_verification()
        url = f'/api/requests/{request_id}/verify/'
        client = self.as_user(self.student)
        self.assertEqual(client.post(url, {'confirmed': False}).status_code, 400)
        response = client.post(url, {'confirmed': False, 'reason': 'Still no power.'})
        self.assertEqual(response.data['status'], 'reopened')
        self.assertEqual(response.data['history'][-1]['remarks'], 'Still no power.')
        self.assign(request_id, self.other_technician)
        self.assertEqual(WorkOrder.objects.filter(request_id=request_id).count(), 2)

    def test_only_the_student_verifies_and_only_when_awaiting(self):
        request_id = self.submit()
        url = f'/api/requests/{request_id}/verify/'
        self.assertEqual(self.client.post(url, {'confirmed': True}).status_code, 409)
        for user in (self.admin, self.technician):
            self.assertEqual(self.as_user(user).post(url, {'confirmed': True}).status_code, 403)

    def test_feedback_rules(self):
        request_id, _ = self.request_awaiting_verification()
        url = f'/api/requests/{request_id}/feedback/'
        client = self.as_user(self.student)
        self.assertEqual(client.post(url, {'rating': 5}).status_code, 409)
        client.post(f'/api/requests/{request_id}/verify/', {'confirmed': True})
        for rating in (0, 6, 'good'):
            self.assertEqual(client.post(url, {'rating': rating}).status_code, 400)
        self.assertEqual(client.post(url, {'rating': 4, 'comment': 'Good work'}).status_code, 201)
        self.assertEqual(client.post(url, {'rating': 5}).status_code, 409)
        self.assertEqual(client.get(url).data['rating'], 4)
        self.assertEqual(self.as_user(self.admin).get('/api/feedback/').data['count'], 1)
        self.assertEqual(self.as_user(self.other_student).get('/api/feedback/').data['count'], 0)
        self.assertEqual(self.as_user(self.technician).get('/api/feedback/').status_code, 403)

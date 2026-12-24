"""Unit tests: single functions and database constraints, without HTTP."""
from datetime import date

from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.test import SimpleTestCase
from django.utils import timezone

from accounts.models import User
from config.exceptions import ConflictError
from feedback.models import Feedback
from maintenance.models import Attachment, MaintenanceRequest, RequestStatus, StatusHistory
from maintenance.services import ALLOWED_TRANSITIONS, change_status, classify_priority
from maintenance.uploads import clean_file_name
from preventive.models import PreventiveMaintenance
from preventive.services import next_date
from work_orders.models import WorkOrder

from .base import DormAssistTestCase


class PriorityRuleTests(SimpleTestCase):
    def test_severity_maps_to_priority(self):
        for severity in ('low', 'medium', 'high'):
            self.assertEqual(classify_priority(severity, False), severity)

    def test_safety_hazard_is_always_urgent(self):
        for severity in ('low', 'medium', 'high'):
            self.assertEqual(classify_priority(severity, True), 'urgent')


class RecurrenceRuleTests(SimpleTestCase):
    def test_on_time_completion_keeps_the_rhythm(self):
        self.assertEqual(next_date(date(2026, 3, 1), 30, date(2026, 3, 3)), date(2026, 3, 31))

    def test_very_late_completion_starts_from_completion_date(self):
        self.assertEqual(next_date(date(2026, 1, 1), 30, date(2026, 6, 1)), date(2026, 7, 1))


class FileNameTests(SimpleTestCase):
    def test_folders_are_removed_from_uploaded_names(self):
        self.assertEqual(clean_file_name('C:\\temp\\private/holiday.png'), 'holiday.png')


class TransitionTests(DormAssistTestCase):
    def make_request(self, status):
        return MaintenanceRequest.objects.create(
            student=self.student, room=self.room, category=self.category, title='Unit', description='Unit',
            severity='low', priority='low', status=status,
            closed_at=timezone.now() if status == 'closed' else None,
        )

    def test_every_transition_is_either_allowed_or_rejected(self):
        for old in RequestStatus.values:
            for new in RequestStatus.values:
                item = self.make_request(old)
                with self.subTest(old=old, new=new):
                    if new in ALLOWED_TRANSITIONS[old]:
                        change_status(item, new, self.admin)
                        self.assertEqual(item.status, new)
                        self.assertEqual(StatusHistory.objects.filter(request=item).count(), 1)
                    else:
                        with self.assertRaises(ConflictError):
                            change_status(item, new, self.admin)
                        self.assertEqual(StatusHistory.objects.filter(request=item).count(), 0)


class DatabaseConstraintTests(DormAssistTestCase):
    def setUp(self):
        super().setUp()
        self.item = MaintenanceRequest.objects.create(
            student=self.student, room=self.room, category=self.category, title='Unit', description='Unit',
            severity='low', priority='low',
        )

    def assert_rejected(self, action):
        with self.assertRaises(IntegrityError), transaction.atomic():
            action()

    def test_second_active_work_order_is_rejected_by_the_database(self):
        def create():
            WorkOrder.objects.create(request=self.item, technician=self.technician, assigned_by=self.admin)
        create()
        self.assert_rejected(create)

    def test_rating_must_be_between_one_and_five(self):
        for rating in (0, 6):
            self.assert_rejected(lambda: Feedback.objects.create(request=self.item, rating=rating))

    def test_attachment_needs_exactly_one_parent(self):
        order = WorkOrder.objects.create(request=self.item, technician=self.technician, assigned_by=self.admin)
        fields = {
            'uploaded_by': self.student, 'file_name': 'a.png', 'file_path': 'a.png',
            'file_type': 'image/png', 'file_size': 1,
        }
        self.assert_rejected(lambda: Attachment.objects.create(**fields))
        self.assert_rejected(lambda: Attachment.objects.create(request=self.item, work_order=order, **fields))

    def test_interval_must_be_positive(self):
        self.assert_rejected(lambda: PreventiveMaintenance.objects.create(
            equipment=self.equipment, technician=self.technician, created_by=self.admin,
            activity_name='Check', scheduled_date=date(2026, 1, 1), interval_days=0,
        ))

    def test_invalid_status_and_role_are_rejected(self):
        self.assert_rejected(lambda: MaintenanceRequest.objects.filter(pk=self.item.pk).update(status='lost'))
        self.assert_rejected(lambda: User.objects.filter(pk=self.student.pk).update(role='boss'))

    def test_referenced_records_are_protected(self):
        with self.assertRaises(ProtectedError):
            self.room.delete()

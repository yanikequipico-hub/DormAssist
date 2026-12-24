import uuid

from django.conf import settings
from django.db import models
from django.db.models import Case, IntegerField, Q, Value, When
from django.utils import timezone


class Severity(models.TextChoices):
    LOW = 'low', 'Low'
    MEDIUM = 'medium', 'Medium'
    HIGH = 'high', 'High'


class Priority(models.TextChoices):
    LOW = 'low', 'Low'
    MEDIUM = 'medium', 'Medium'
    HIGH = 'high', 'High'
    URGENT = 'urgent', 'Urgent'


class RequestStatus(models.TextChoices):
    PENDING = 'pending', 'Pending'
    ASSIGNED = 'assigned', 'Assigned'
    IN_PROGRESS = 'in_progress', 'In Progress'
    AWAITING_VERIFICATION = 'awaiting_verification', 'Awaiting Verification'
    CLOSED = 'closed', 'Closed'
    REOPENED = 'reopened', 'Reopened'
    CANCELLED = 'cancelled', 'Cancelled'


FINISHED_STATUSES = [RequestStatus.CLOSED, RequestStatus.CANCELLED]


class Category(models.Model):
    category_id = models.BigAutoField(primary_key=True)
    category_name = models.CharField(max_length=60, unique=True)
    description = models.CharField(max_length=255, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = 'categories'
        ordering = ['category_name']

    def __str__(self):
        return self.category_name


class MaintenanceRequestQuerySet(models.QuerySet):
    def visible_to(self, user):
        """Object-level access: students see their own, technicians see assigned ones."""
        if user.is_administrator:
            return self
        if user.is_technician:
            return self.filter(
                work_orders__technician=user,
                work_orders__status__in=['assigned', 'in_progress', 'completed'],
            ).distinct()
        return self.filter(student=user)

    def with_priority_rank(self):
        """Allows sorting by urgency instead of alphabetically."""
        ranks = [When(priority=value, then=Value(rank)) for rank, value in enumerate(Priority.values)]
        return self.annotate(priority_rank=Case(*ranks, output_field=IntegerField()))


class MaintenanceRequest(models.Model):
    request_id = models.BigAutoField(primary_key=True)
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='maintenance_requests'
    )
    # The room is stored even when equipment is selected. Equipment can be moved
    # later, and this column keeps the place where the problem was reported.
    room = models.ForeignKey('facilities.Room', on_delete=models.PROTECT, related_name='maintenance_requests')
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name='maintenance_requests')
    equipment = models.ForeignKey(
        'facilities.Equipment', on_delete=models.PROTECT, null=True, blank=True,
        related_name='maintenance_requests',
    )
    title = models.CharField(max_length=120)
    description = models.TextField(max_length=2000)
    safety_hazard = models.BooleanField(default=False)
    severity = models.CharField(max_length=10, choices=Severity.choices)
    priority = models.CharField(max_length=10, choices=Priority.choices)
    status = models.CharField(max_length=25, choices=RequestStatus.choices, default=RequestStatus.PENDING)
    created_at = models.DateTimeField(default=timezone.now, editable=False)
    updated_at = models.DateTimeField(auto_now=True)
    closed_at = models.DateTimeField(null=True, blank=True)

    objects = MaintenanceRequestQuerySet.as_manager()

    class Meta:
        db_table = 'maintenance_requests'
        ordering = ['-created_at', '-request_id']
        indexes = [
            models.Index(fields=['status', 'priority'], name='idx_request_status_priority'),
            models.Index(fields=['student', 'status'], name='idx_request_student_status'),
            models.Index(fields=['created_at'], name='idx_request_created'),
        ]
        constraints = [
            models.CheckConstraint(condition=Q(severity__in=Severity.values), name='ck_request_severity_valid'),
            models.CheckConstraint(condition=Q(priority__in=Priority.values), name='ck_request_priority_valid'),
            models.CheckConstraint(condition=Q(status__in=RequestStatus.values), name='ck_request_status_valid'),
            models.CheckConstraint(
                condition=(
                    Q(status=RequestStatus.CLOSED, closed_at__isnull=False)
                    | (~Q(status=RequestStatus.CLOSED) & Q(closed_at__isnull=True))
                ),
                name='ck_request_closed_at_matches_status',
            ),
        ]

    def __str__(self):
        return f'#{self.request_id} {self.title}'


def attachment_path(instance, filename):
    """Store files under a random name so the original name cannot influence the path."""
    extension = 'png' if instance.file_type == 'image/png' else 'jpg'
    return f'attachments/{uuid.uuid4().hex}.{extension}'


class Attachment(models.Model):
    attachment_id = models.BigAutoField(primary_key=True)
    request = models.ForeignKey(
        MaintenanceRequest, on_delete=models.PROTECT, null=True, blank=True, related_name='attachments'
    )
    work_order = models.ForeignKey(
        'work_orders.WorkOrder', on_delete=models.PROTECT, null=True, blank=True, related_name='attachments'
    )
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='attachments'
    )
    file_name = models.CharField(max_length=150)
    file_path = models.FileField(upload_to=attachment_path, max_length=255)
    file_type = models.CharField(max_length=20)
    file_size = models.PositiveIntegerField()
    uploaded_at = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        db_table = 'attachments'
        ordering = ['uploaded_at', 'attachment_id']
        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(request__isnull=False, work_order__isnull=True)
                    | Q(request__isnull=True, work_order__isnull=False)
                ),
                name='ck_attachment_exactly_one_parent',
            ),
            models.CheckConstraint(
                condition=Q(file_type__in=['image/jpeg', 'image/png']), name='ck_attachment_type_valid'
            ),
        ]

    def __str__(self):
        return self.file_name

    @property
    def parent_request(self):
        return self.request or self.work_order.request


class StatusHistory(models.Model):
    """Audit trail. When old_status equals new_status the row is an administrative note."""

    history_id = models.BigAutoField(primary_key=True)
    request = models.ForeignKey(MaintenanceRequest, on_delete=models.PROTECT, related_name='status_history')
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='status_changes'
    )
    # Empty only for the first row, when the request is created.
    old_status = models.CharField(max_length=25, choices=RequestStatus.choices, blank=True)
    new_status = models.CharField(max_length=25, choices=RequestStatus.choices)
    remarks = models.TextField(blank=True)
    changed_at = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        db_table = 'status_history'
        ordering = ['changed_at', 'history_id']
        indexes = [models.Index(fields=['request', 'changed_at'], name='idx_history_request_time')]
        constraints = [
            models.CheckConstraint(
                condition=Q(new_status__in=RequestStatus.values), name='ck_history_new_status_valid'
            ),
            models.CheckConstraint(
                condition=Q(old_status='') | Q(old_status__in=RequestStatus.values),
                name='ck_history_old_status_valid',
            ),
        ]

    def __str__(self):
        return f'{self.request_id}: {self.old_status or "new"} -> {self.new_status}'

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone


class WorkOrderStatus(models.TextChoices):
    ASSIGNED = 'assigned', 'Assigned'
    IN_PROGRESS = 'in_progress', 'In Progress'
    COMPLETED = 'completed', 'Completed'
    # Kept for the record after another technician takes over.
    REASSIGNED = 'reassigned', 'Reassigned'


ACTIVE_STATUSES = [WorkOrderStatus.ASSIGNED, WorkOrderStatus.IN_PROGRESS]


class WorkOrderQuerySet(models.QuerySet):
    def visible_to(self, user):
        if user.is_administrator:
            return self
        if user.is_technician:
            return self.filter(technician=user).exclude(status=WorkOrderStatus.REASSIGNED)
        return self.none()


class WorkOrder(models.Model):
    work_order_id = models.BigAutoField(primary_key=True)
    request = models.ForeignKey(
        'maintenance.MaintenanceRequest', on_delete=models.PROTECT, related_name='work_orders'
    )
    technician = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='work_orders'
    )
    assigned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='assigned_work_orders'
    )
    repair_notes = models.TextField(blank=True)
    status = models.CharField(
        max_length=15, choices=WorkOrderStatus.choices, default=WorkOrderStatus.ASSIGNED
    )
    assigned_at = models.DateTimeField(default=timezone.now, editable=False)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    objects = WorkOrderQuerySet.as_manager()

    class Meta:
        db_table = 'work_orders'
        ordering = ['-assigned_at', '-work_order_id']
        indexes = [models.Index(fields=['technician', 'status'], name='idx_work_order_tech_status')]
        constraints = [
            # The database itself guarantees a single active work order per request.
            models.UniqueConstraint(
                fields=['request'],
                condition=Q(status__in=['assigned', 'in_progress']),
                name='uq_one_active_work_order',
            ),
            models.CheckConstraint(condition=Q(status__in=WorkOrderStatus.values), name='ck_work_order_status_valid'),
            models.CheckConstraint(
                condition=(
                    Q(status='completed', completed_at__isnull=False)
                    | (~Q(status='completed') & Q(completed_at__isnull=True))
                ),
                name='ck_work_order_completed_at',
            ),
        ]

    def __str__(self):
        return f'WO-{self.work_order_id} for request #{self.request_id}'

from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone


class PreventiveStatus(models.TextChoices):
    # "Overdue" is not stored. It is a scheduled activity whose date has passed.
    SCHEDULED = 'scheduled', 'Scheduled'
    COMPLETED = 'completed', 'Completed'


class PreventiveQuerySet(models.QuerySet):
    def visible_to(self, user):
        if user.is_administrator:
            return self
        if user.is_technician:
            return self.filter(technician=user)
        return self.none()

    def upcoming(self):
        return self.filter(status=PreventiveStatus.SCHEDULED, scheduled_date__gte=timezone.localdate())

    def overdue(self):
        return self.filter(status=PreventiveStatus.SCHEDULED, scheduled_date__lt=timezone.localdate())


class PreventiveMaintenance(models.Model):
    schedule_id = models.BigAutoField(primary_key=True)
    equipment = models.ForeignKey(
        'facilities.Equipment', on_delete=models.PROTECT, related_name='preventive_activities'
    )
    technician = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='preventive_activities'
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='created_schedules'
    )
    activity_name = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    scheduled_date = models.DateField()
    # Empty means the activity happens only once.
    interval_days = models.PositiveIntegerField(null=True, blank=True)
    status = models.CharField(
        max_length=15, choices=PreventiveStatus.choices, default=PreventiveStatus.SCHEDULED
    )
    inspection_notes = models.TextField(blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    objects = PreventiveQuerySet.as_manager()

    class Meta:
        db_table = 'preventive_maintenance'
        ordering = ['scheduled_date', 'schedule_id']
        indexes = [
            models.Index(fields=['status', 'scheduled_date'], name='idx_preventive_status_date'),
            models.Index(fields=['technician', 'status'], name='idx_preventive_technician'),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(interval_days__isnull=True) | Q(interval_days__gte=1),
                name='ck_preventive_interval_positive',
            ),
            models.CheckConstraint(
                condition=Q(status__in=PreventiveStatus.values), name='ck_preventive_status_valid'
            ),
            models.CheckConstraint(
                condition=(
                    Q(status='completed', completed_at__isnull=False)
                    | Q(status='scheduled', completed_at__isnull=True)
                ),
                name='ck_preventive_completed_at',
            ),
            # Prevents the same open activity from being scheduled twice on one day.
            models.UniqueConstraint(
                fields=['equipment', 'activity_name', 'scheduled_date'],
                condition=Q(status='scheduled'),
                name='uq_preventive_open_activity',
            ),
        ]

    def __str__(self):
        return f'{self.activity_name} on {self.scheduled_date}'

    @property
    def is_overdue(self):
        return self.status == PreventiveStatus.SCHEDULED and self.scheduled_date < timezone.localdate()

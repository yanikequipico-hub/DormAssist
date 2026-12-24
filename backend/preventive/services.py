from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from config.exceptions import ConflictError

from .models import PreventiveMaintenance, PreventiveStatus


def next_date(scheduled_date, interval_days, completed_on):
    """Keep the original rhythm, unless a late completion would make the next date already past."""
    planned = scheduled_date + timedelta(days=interval_days)
    return planned if planned > completed_on else completed_on + timedelta(days=interval_days)


@transaction.atomic
def complete_activity(schedule_id, inspection_notes, equipment_condition=None):
    """Complete an inspection and create the next one if it repeats.

    Returns (completed activity, next activity or None).
    """
    activity = PreventiveMaintenance.objects.select_for_update().select_related('equipment').get(pk=schedule_id)
    if activity.status == PreventiveStatus.COMPLETED:
        raise ConflictError('This activity has already been completed.', 'already_completed')

    activity.status = PreventiveStatus.COMPLETED
    activity.inspection_notes = inspection_notes
    activity.completed_at = timezone.now()
    activity.save(update_fields=['status', 'inspection_notes', 'completed_at'])

    if equipment_condition:
        activity.equipment.condition = equipment_condition
        activity.equipment.save(update_fields=['condition'])

    following = None
    if activity.interval_days:
        following, _ = PreventiveMaintenance.objects.get_or_create(
            equipment=activity.equipment,
            activity_name=activity.activity_name,
            scheduled_date=next_date(activity.scheduled_date, activity.interval_days, timezone.localdate()),
            status=PreventiveStatus.SCHEDULED,
            defaults={
                'technician_id': activity.technician_id,
                'created_by_id': activity.created_by_id,
                'description': activity.description,
                'interval_days': activity.interval_days,
            },
        )
    return activity, following

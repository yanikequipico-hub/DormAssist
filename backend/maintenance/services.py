"""Business rules for maintenance requests.

Views call these functions instead of changing the status themselves, so every
transition is validated and recorded in one place.
"""
from django.db import transaction
from django.utils import timezone

from config.exceptions import ConflictError

from .models import FINISHED_STATUSES, MaintenanceRequest, Priority, RequestStatus, Severity, StatusHistory

ALLOWED_TRANSITIONS = {
    RequestStatus.PENDING: {RequestStatus.ASSIGNED, RequestStatus.CANCELLED},
    RequestStatus.ASSIGNED: {RequestStatus.IN_PROGRESS},
    # Back to Assigned happens when an administrator reassigns a started repair.
    RequestStatus.IN_PROGRESS: {RequestStatus.AWAITING_VERIFICATION, RequestStatus.ASSIGNED},
    RequestStatus.AWAITING_VERIFICATION: {RequestStatus.CLOSED, RequestStatus.REOPENED},
    RequestStatus.REOPENED: {RequestStatus.ASSIGNED, RequestStatus.CANCELLED},
    RequestStatus.CLOSED: set(),
    RequestStatus.CANCELLED: set(),
}


def classify_priority(severity, safety_hazard):
    """Rule-based classification: a safety hazard always wins over severity."""
    if safety_hazard:
        return Priority.URGENT
    return {
        Severity.HIGH: Priority.HIGH,
        Severity.MEDIUM: Priority.MEDIUM,
        Severity.LOW: Priority.LOW,
    }[severity]


def lock_request(request_id):
    """Load the newest version of a request. Must be called inside a transaction."""
    return MaintenanceRequest.objects.select_for_update().get(pk=request_id)


def add_note(maintenance_request, user, remarks):
    """Record an administrative change that does not alter the status."""
    return StatusHistory.objects.create(
        request=maintenance_request,
        changed_by=user,
        old_status=maintenance_request.status,
        new_status=maintenance_request.status,
        remarks=remarks,
    )


def change_status(maintenance_request, new_status, user, remarks=''):
    """Apply one workflow transition and write the matching history row."""
    old_status = maintenance_request.status
    if new_status not in ALLOWED_TRANSITIONS[old_status]:
        raise ConflictError(
            f'A request that is {RequestStatus(old_status).label} cannot be changed to '
            f'{RequestStatus(new_status).label}.',
            'invalid_transition',
        )
    maintenance_request.status = new_status
    maintenance_request.closed_at = timezone.now() if new_status == RequestStatus.CLOSED else None
    maintenance_request.save(update_fields=['status', 'closed_at', 'updated_at'])
    StatusHistory.objects.create(
        request=maintenance_request,
        changed_by=user,
        old_status=old_status,
        new_status=new_status,
        remarks=remarks,
    )
    return maintenance_request


@transaction.atomic
def create_request(student, **data):
    maintenance_request = MaintenanceRequest.objects.create(
        student=student,
        status=RequestStatus.PENDING,
        priority=classify_priority(data['severity'], data.get('safety_hazard', False)),
        **data,
    )
    StatusHistory.objects.create(
        request=maintenance_request,
        changed_by=student,
        new_status=RequestStatus.PENDING,
        remarks='Request submitted.',
    )
    return maintenance_request


@transaction.atomic
def edit_request(request_id, **data):
    """Student edit. Only pending requests may change."""
    item = lock_request(request_id)
    if item.status != RequestStatus.PENDING:
        raise ConflictError('Only pending requests can be edited.', 'not_editable')

    was_overridden = item.priority != classify_priority(item.severity, item.safety_hazard)
    newly_hazardous = data.get('safety_hazard', False) and not item.safety_hazard
    for field, value in data.items():
        setattr(item, field, value)
    # Keep an administrator's manual priority, unless the student now reports a hazard.
    if newly_hazardous or not was_overridden:
        item.priority = classify_priority(item.severity, item.safety_hazard)
    item.save()
    return item


@transaction.atomic
def override_priority(request_id, priority, user):
    item = lock_request(request_id)
    if item.status in FINISHED_STATUSES:
        raise ConflictError('The priority of a finished request cannot be changed.', 'not_editable')
    if item.priority != priority:
        old_label = Priority(item.priority).label
        item.priority = priority
        item.save(update_fields=['priority', 'updated_at'])
        add_note(item, user, f'Priority changed from {old_label} to {Priority(priority).label}.')
    return item


@transaction.atomic
def cancel_request(request_id, user, remarks=''):
    item = lock_request(request_id)
    if user.is_student and item.status != RequestStatus.PENDING:
        raise ConflictError('Only pending requests can be cancelled.', 'invalid_transition')
    return change_status(item, RequestStatus.CANCELLED, user, remarks or 'Cancelled by student.')


@transaction.atomic
def verify_request(request_id, user, confirmed, reason=''):
    item = lock_request(request_id)
    if item.status != RequestStatus.AWAITING_VERIFICATION:
        raise ConflictError('This request is not awaiting verification.', 'invalid_transition')
    if confirmed:
        return change_status(item, RequestStatus.CLOSED, user, 'Repair confirmed by student.')
    return change_status(item, RequestStatus.REOPENED, user, reason)

"""Assignment and repair rules. Each function changes the work order and its request together."""
from django.db import transaction
from django.utils import timezone

from config.exceptions import ConflictError
from maintenance.models import RequestStatus
from maintenance.services import add_note, change_status, lock_request

from .models import ACTIVE_STATUSES, WorkOrder, WorkOrderStatus


def lock_work_order(work_order_id):
    return WorkOrder.objects.select_for_update().select_related('request', 'technician').get(pk=work_order_id)


@transaction.atomic
def assign_technician(request_id, technician, admin):
    item = lock_request(request_id)
    if item.work_orders.filter(status__in=ACTIVE_STATUSES).exists():
        raise ConflictError('This request already has an active work order.', 'active_work_order_exists')
    change_status(item, RequestStatus.ASSIGNED, admin, f'Assigned to {technician.full_name}.')
    return WorkOrder.objects.create(request=item, technician=technician, assigned_by=admin)


@transaction.atomic
def reassign_technician(work_order_id, technician, admin, reason=''):
    """Close the current work order as Reassigned and open a new one for the same request."""
    order = lock_work_order(work_order_id)
    if order.status not in ACTIVE_STATUSES:
        raise ConflictError('Only an active work order can be reassigned.', 'invalid_transition')
    if order.technician_id == technician.pk:
        raise ConflictError('This work order is already assigned to that technician.', 'same_technician')

    was_started = order.status == WorkOrderStatus.IN_PROGRESS
    order.status = WorkOrderStatus.REASSIGNED
    order.save(update_fields=['status'])

    remarks = f'Reassigned from {order.technician.full_name} to {technician.full_name}.'
    if reason:
        remarks = f'{remarks} {reason}'
    if was_started:
        change_status(order.request, RequestStatus.ASSIGNED, admin, remarks)
    else:
        add_note(order.request, admin, remarks)
    return WorkOrder.objects.create(request=order.request, technician=technician, assigned_by=admin)


@transaction.atomic
def update_progress(work_order_id, technician, start=False, repair_notes=None):
    """Start the repair and/or save repair notes."""
    order = lock_work_order(work_order_id)
    if order.status not in ACTIVE_STATUSES:
        raise ConflictError('This work order is no longer active.', 'invalid_transition')
    if start:
        if order.status != WorkOrderStatus.ASSIGNED:
            raise ConflictError('This repair has already been started.', 'invalid_transition')
        order.status = WorkOrderStatus.IN_PROGRESS
        order.started_at = timezone.now()
        change_status(order.request, RequestStatus.IN_PROGRESS, technician, 'Repair started.')
    if repair_notes is not None:
        if order.status != WorkOrderStatus.IN_PROGRESS:
            raise ConflictError('Start the repair before adding notes.', 'invalid_transition')
        order.repair_notes = repair_notes
    order.save(update_fields=['status', 'started_at', 'repair_notes'])
    return order


@transaction.atomic
def complete_repair(work_order_id, technician, repair_notes):
    order = lock_work_order(work_order_id)
    if order.status != WorkOrderStatus.IN_PROGRESS:
        raise ConflictError('Only a repair in progress can be completed.', 'invalid_transition')
    order.status = WorkOrderStatus.COMPLETED
    order.repair_notes = repair_notes
    order.completed_at = timezone.now()
    order.save(update_fields=['status', 'repair_notes', 'completed_at'])
    change_status(
        order.request, RequestStatus.AWAITING_VERIFICATION, technician,
        'Repair completed. Waiting for the student to verify.',
    )
    return order

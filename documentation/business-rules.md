# Business rules

The rules live in the `services.py` file of each Django app, with input checks in `serializers.py`. The interface hides actions that are not allowed, but the API checks every rule itself.

## Request lifecycle

```mermaid
stateDiagram-v2
    [*] --> Pending: student submits
    Pending --> Assigned: admin assigns
    Pending --> Cancelled: student or admin cancels
    Assigned --> InProgress: technician starts
    InProgress --> AwaitingVerification: technician completes
    InProgress --> Assigned: admin reassigns
    AwaitingVerification --> Closed: student confirms
    AwaitingVerification --> Reopened: student rejects
    Reopened --> Assigned: admin assigns again
    Reopened --> Cancelled: admin cancels
    Closed --> [*]
    Cancelled --> [*]
```

Any other change is refused with 409. Each change saves who made it, when, the old and new status, and remarks.

## Roles

| Action | Student | Technician | Administrator |
|---|---|---|---|
| See requests | Own | Currently or previously repaired by them | All |
| Submit a request | Yes | – | – |
| Edit a request | Own, while Pending | – | Priority only |
| Cancel a request | Own, while Pending | – | Pending or Reopened, with a reason |
| Assign and reassign | – | – | Yes |
| Start, note and complete repairs | – | Own work orders | – |
| Confirm or reject a repair | Own | – | – |
| Give feedback | Own closed requests | – | – |
| Read feedback | Own | – | All |
| Manage facilities, categories, users and schedules | – | – | Yes |
| Complete inspections | – | Own | – |

A technician loses access to a request when it is reassigned to someone else.

## Priority

Priority uses fixed rules, without any artificial intelligence. The first matching rule wins:

1. A reported safety hazard is **Urgent**.
2. High severity is **High**.
3. Medium severity is **Medium**.
4. Low severity is **Low**.

- The server calculates the priority; a value sent by a student is ignored.
- Editing a pending request recalculates it.
- An administrator can override it until the request is closed or cancelled. The change is recorded as a note in the history.
- An override survives later student edits, except when the student newly reports a safety hazard. Then the request becomes Urgent.

## Requests and photos

- Selected equipment must be in the selected room.
- Deactivated categories cannot be used for new requests. Existing requests keep them.
- Requests are never deleted.
- Photos are JPEG or PNG, up to 5 MB each and 5 per request or work order.
- Students add or remove photos while the request is Pending or Reopened. Technicians add or remove evidence while the repair is In Progress.

## Work orders

- Only active technicians can be assigned.
- A request has at most one active work order, checked by the service and by the database.
- Notes can be added after the repair has started. Completion needs at least 10 characters of notes.
- Reassignment keeps the old work order with the status Reassigned and creates a new one. If the repair had started, the request returns to Assigned.
- A reopened request gets a new work order, so earlier attempts stay visible.

## Verification and feedback

- Only the student who reported the problem can verify it, and only while it is Awaiting Verification.
- Rejecting a repair needs a reason of at least 5 characters.
- Feedback is a rating from 1 to 5 with an optional comment. It is given once, after the request is closed, and cannot be edited.

## Preventive maintenance

- New activities cannot be scheduled in the past.
- An activity is **overdue** when its date has passed and it is not completed. This is calculated, not stored.
- Completing a repeating activity creates exactly one next activity. The next date is the scheduled date plus the interval. If that date is not in the future because the work was very late, it is the completion date plus the interval.
- Completing an activity twice returns 409.
- Completed activities cannot be edited or deleted.
- The technician may update the equipment condition while completing an inspection.

## Accounts

- Public registration always creates a student.
- Administrators create technicians and students. Administrator accounts are created only with `python manage.py createsuperuser`.
- A role cannot be changed after the account is created.
- Suspended users are blocked immediately, including those already signed in.
- Suspending a user or changing a password revokes the user's refresh tokens.
- Users with maintenance records cannot be deleted, only suspended.

## Dashboards

- Student "Pending" counts Pending and Reopened; "In progress" counts Assigned and In Progress.
- "Open" means not Closed and not Cancelled. "Urgent" counts open requests only.
- Average resolution time runs from submission to closing, for closed requests.
- The period filter in Analytics covers requests created in that period. The monthly chart always shows the last six months; technician workload and inspections always show current totals.

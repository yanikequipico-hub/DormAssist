# REST API specification

Base URL: `http://localhost:8000/api`. All paths end with a slash. The API has **62 operations**.

A ready-to-run Postman collection is in [`postman/`](postman/DormAssist.postman_collection.json); see [Using Postman](#using-postman).

## Conventions

**Authentication.** Send `Authorization: Bearer <access token>` on every call except register, login and refresh. Access tokens last 15 minutes. Refresh tokens last 1 day, work once, and are replaced on every refresh.

**Bodies.** JSON, except photo uploads, which use `multipart/form-data`. Unknown or protected fields (owner, status, role on registration, and so on) are ignored.

**Lists** are paginated:

```json
{ "count": 22, "next": "http://…?page=2", "previous": null, "results": [] }
```

| Parameter | Meaning |
|---|---|
| `page`, `page_size` | Page number and size (default 10, maximum 100) |
| `search` | Text search in the fields listed for each resource |
| `ordering` | Field name; prefix with `-` for descending |

Choice filters accept several values separated by commas, for example `?status=pending,reopened`. Dates use `YYYY-MM-DD`; booleans use `true` or `false`. An invalid filter value returns 400.

**Errors** always have this shape. `errors` is only filled in for validation errors:

```json
{
  "detail": "The selected equipment is not in the selected room.",
  "code": "validation_error",
  "errors": { "equipment_id": ["The selected equipment is not in the selected room."] }
}
```

| Status | Meaning |
|---|---|
| 200 / 201 / 204 | Success / created / success without content |
| 400 | Invalid input |
| 401 | Missing, expired or invalid token, or wrong login details |
| 403 | Signed in, but the role is not allowed (also: suspended account at login) |
| 404 | The record does not exist **or** the user may not see it |
| 409 | Valid input that conflicts with the current state, such as a second active work order |
| 429 | Too many login or registration attempts |

**Roles** below: S = student, T = technician, A = administrator.

## Authentication and profile

| Method | Path | Roles | Body | Success |
|---|---|---|---|---|
| POST | `/auth/register/` | public | `full_name`, `student_id`, `email`, `password`, `phone`? | 201, always a student account |
| POST | `/auth/login/` | public | `email`, `password` | 200 `{access, refresh, user}` |
| POST | `/auth/refresh/` | public | `refresh` | 200 `{access, refresh}` |
| POST | `/auth/logout/` | S T A | `refresh` | 204, the refresh token is revoked |
| GET | `/auth/profile/` | S T A | – | 200 |
| PATCH | `/auth/profile/` | S T A | `full_name`?, `phone`?, `room_id`? (students only) | 200 |
| POST | `/auth/change-password/` | S T A | `current_password`, `new_password` | 200, all refresh tokens are revoked |

Fields marked `?` are optional. Login is limited to 20 attempts per minute and registration to 20 per hour for each address.

## Users

| Method | Path | Roles | Body | Success |
|---|---|---|---|---|
| GET | `/users/` | A | – | 200 list |
| POST | `/users/` | A | `full_name`, `email`, `role` (`student` or `technician`), `password`, `student_id` (students), `phone`?, `room_id`? | 201 |
| GET | `/users/{id}/` | A | – | 200 |
| PATCH | `/users/{id}/` | A | Any of the above except `role`; `is_active` suspends or reactivates | 200 |
| DELETE | `/users/{id}/` | A | – | 204, or 409 if the user has records |

Filters: `role`, `is_active`. Search: name, email, student ID, phone. Ordering: `full_name`, `email`, `role`, `created_at`.
Administrator accounts are listed but return 403 when changed or deleted here.

## Buildings

| Method | Path | Roles | Body | Success |
|---|---|---|---|---|
| GET | `/buildings/` | S T A | – | 200 list |
| POST | `/buildings/` | A | `building_name`, `location`, `total_floors`, `description`? | 201 |
| GET | `/buildings/{id}/` | S T A | – | 200 |
| PATCH | `/buildings/{id}/` | A | Any of the above | 200 |
| DELETE | `/buildings/{id}/` | A | – | 204, or 409 if it has rooms |

Search: name, location. Ordering: `building_name`, `location`, `total_floors`, `created_at`.

## Rooms

| Method | Path | Roles | Body | Success |
|---|---|---|---|---|
| GET | `/rooms/` | S T A | – | 200 list |
| POST | `/rooms/` | A | `building_id`, `room_number`, `floor_number`, `capacity`?, `description`? | 201 |
| GET | `/rooms/{id}/` | S T A | – | 200 |
| PATCH | `/rooms/{id}/` | A | Any of the above | 200 |
| DELETE | `/rooms/{id}/` | A | – | 204, or 409 if it is in use |

Filters: `building`, `floor`. Search: room number, building, description. Ordering: `room_number`, `floor_number`, `capacity`, `building__building_name`.

## Equipment

| Method | Path | Roles | Body | Success |
|---|---|---|---|---|
| GET | `/equipment/` | S T A | – | 200 list |
| POST | `/equipment/` | A | `room_id`, `equipment_name`, `asset_code`, `installation_date`?, `condition`?, `description`? | 201 |
| GET | `/equipment/{id}/` | S T A | – | 200 |
| PATCH | `/equipment/{id}/` | A | Any of the above | 200 |
| DELETE | `/equipment/{id}/` | A | – | 204, or 409 if it has history |
| GET | `/equipment/{id}/history/` | A | – | 200, requests and inspections of this equipment |

`condition`: `operational`, `needs_maintenance`, `under_repair`, `out_of_service`.
Filters: `room`, `building`, `condition`. Search: name, asset code, room, building. Ordering: `equipment_name`, `asset_code`, `condition`, `installation_date`, `created_at`.

## Categories

| Method | Path | Roles | Body | Success |
|---|---|---|---|---|
| GET | `/categories/` | S T A | – | 200 list |
| POST | `/categories/` | A | `category_name`, `description`?, `is_active`? | 201 |
| GET | `/categories/{id}/` | S T A | – | 200 |
| PATCH | `/categories/{id}/` | A | Any of the above | 200 |
| DELETE | `/categories/{id}/` | A | – | 204, or 409 if requests use it |

Filter: `is_active`. Search: name, description. Ordering: `category_name`, `is_active`.

## Maintenance requests

| Method | Path | Roles | Body | Success |
|---|---|---|---|---|
| GET | `/requests/` | S T A | – | 200 list of the records the user may see |
| POST | `/requests/` | S | `room_id`, `category_id`, `title` (5–120), `description` (10–2000), `severity`, `safety_hazard`?, `equipment_id`? | 201 |
| GET | `/requests/{id}/` | S T A | – | 200 with work orders, photos, history and feedback |
| PATCH | `/requests/{id}/` | S A | Student: any field above while pending. Administrator: only `priority` | 200 |
| POST | `/requests/{id}/cancel/` | S A | `remarks` (required for administrators) | 200 |
| POST | `/requests/{id}/verify/` | S | `confirmed`; `reason` (at least 5 characters) when `false` | 200, Closed or Reopened |
| GET | `/requests/{id}/history/` | S T A | – | 200 list of status changes |
| GET | `/requests/{id}/attachments/` | S T A | – | 200 list of photos |
| POST | `/requests/{id}/attachments/` | S T | form-data `file` | 201 |
| GET | `/requests/{id}/feedback/` | S A | – | 200, or 404 if there is none |
| POST | `/requests/{id}/feedback/` | S | `rating` (1–5), `comment`? | 201 |
| GET | `/attachments/{id}/` | S T A | – | 200, the image itself |
| DELETE | `/attachments/{id}/` | S T | – | 204, only by the uploader while still editable |

`severity`: `low`, `medium`, `high`. `priority`: `low`, `medium`, `high`, `urgent`.
`status`: `pending`, `assigned`, `in_progress`, `awaiting_verification`, `closed`, `reopened`, `cancelled`.

Filters: `status`, `priority`, `category`, `building`, `room`, `safety_hazard`, `created_from`, `created_to`. Search: request number, title, description, student, room, building. Ordering: `request_id`, `created_at`, `updated_at`, `status`, `title`, `priority_rank` (use `-priority_rank` for most urgent first).

Requests have no DELETE operation: they are cancelled, so their history is kept.

## Work orders

| Method | Path | Roles | Body | Success |
|---|---|---|---|---|
| GET | `/work-orders/` | T A | – | 200 list |
| POST | `/work-orders/` | A | `request_id`, `technician_id` | 201, the request becomes Assigned |
| GET | `/work-orders/{id}/` | T A | – | 200 |
| PATCH | `/work-orders/{id}/` | T | `status: "in_progress"` starts the repair; `repair_notes` | 200 |
| POST | `/work-orders/{id}/complete/` | T | `repair_notes` (at least 10 characters) | 200, the request awaits verification |
| POST | `/work-orders/{id}/reassign/` | A | `technician_id`, `reason`? | 201, returns the **new** work order |

`status`: `assigned`, `in_progress`, `completed`, `reassigned`.
Filters: `status`, `priority`, `technician`, `request`, `building`. Search: work order or request number, title, technician, room, building. Ordering: `work_order_id`, `assigned_at`, `completed_at`, `status`, `priority_rank`.

## Preventive maintenance

| Method | Path | Roles | Body | Success |
|---|---|---|---|---|
| GET | `/preventive/` | T A | – | 200 list |
| POST | `/preventive/` | A | `equipment_id`, `technician_id`, `activity_name`, `scheduled_date`, `interval_days`?, `description`? | 201 |
| GET | `/preventive/{id}/` | T A | – | 200 |
| PATCH | `/preventive/{id}/` | A | Any of the above while scheduled | 200 |
| DELETE | `/preventive/{id}/` | A | – | 204, or 409 if completed |
| POST | `/preventive/{id}/complete/` | T | `inspection_notes` (at least 5 characters), `equipment_condition`? | 200 with `next_activity` or `null` |

Filters: `status`, `timeframe` (`upcoming` or `overdue`), `technician`, `equipment`, `building`, `date_from`, `date_to`. Search: activity, equipment, asset code, technician, room, building. Ordering: `scheduled_date`, `completed_at`, `activity_name`, `status`.

## Feedback and dashboards

| Method | Path | Roles | Success |
|---|---|---|---|
| GET | `/feedback/` | S A | 200 list; students see only their own |
| GET | `/dashboard/student/` | S | 200 counts, repairs to verify, recent activity |
| GET | `/dashboard/technician/` | T | 200 counts, recent work orders, inspections |
| GET | `/dashboard/admin/` | A | 200 counts, charts, workload, inspections, satisfaction. `?days=N` limits the request and feedback figures to requests created in the last N days |

Feedback filters: `rating`, `category`, `building`. Search: comment, request title, student. Ordering: `created_at`, `rating`.

## Using Postman

1. Fill the database with `python manage.py seed_demo` and start the backend.
2. In Postman choose **Import** and select `documentation/postman/DormAssist.postman_collection.json`.
3. Run the folders in order. Each request checks its status code and saves the tokens and IDs that later requests need.
4. For *Upload photo*, select `sample-photo.png` from the same folder in the **Body** tab.

The collection creates one student and one technician per run, with a completed request. To remove them, reset the database as described in the [README](../README.md#troubleshooting).

# Database design

SQLite, managed only through Django ORM models and migrations. There are 11 application tables. Django, Simple JWT and the migration system add a few technical tables (`django_*`, `auth_*`, `token_blacklist_*`).

## Entity relationship diagram

The diagram uses Mermaid. GitHub and GitLab display it directly; PyCharm needs the *Mermaid* plugin.

```mermaid
erDiagram
    USERS ||--o{ MAINTENANCE_REQUESTS : "reports"
    ROOMS |o--o{ USERS : "houses"
    BUILDINGS ||--o{ ROOMS : "contains"
    ROOMS ||--o{ EQUIPMENT : "holds"
    ROOMS ||--o{ MAINTENANCE_REQUESTS : "location of"
    CATEGORIES ||--o{ MAINTENANCE_REQUESTS : "classifies"
    EQUIPMENT |o--o{ MAINTENANCE_REQUESTS : "affected by"
    MAINTENANCE_REQUESTS ||--o{ WORK_ORDERS : "handled by"
    USERS ||--o{ WORK_ORDERS : "technician"
    USERS ||--o{ WORK_ORDERS : "assigned_by"
    MAINTENANCE_REQUESTS |o--o{ ATTACHMENTS : "problem photos"
    WORK_ORDERS |o--o{ ATTACHMENTS : "repair evidence"
    USERS ||--o{ ATTACHMENTS : "uploaded_by"
    MAINTENANCE_REQUESTS ||--|{ STATUS_HISTORY : "records"
    USERS ||--o{ STATUS_HISTORY : "changed_by"
    MAINTENANCE_REQUESTS ||--o| FEEDBACK : "rated by"
    EQUIPMENT ||--o{ PREVENTIVE_MAINTENANCE : "inspected in"
    USERS ||--o{ PREVENTIVE_MAINTENANCE : "technician"
    USERS ||--o{ PREVENTIVE_MAINTENANCE : "created_by"

    USERS {
        bigint user_id PK
        varchar full_name
        varchar student_id UK "students only"
        varchar email UK
        varchar password "bcrypt hash"
        varchar role
        varchar phone
        bigint room_id FK "nullable"
        bool is_active
        datetime created_at
        datetime last_login
    }
    BUILDINGS {
        bigint building_id PK
        varchar building_name UK
        varchar location
        int total_floors
        text description
        datetime created_at
    }
    ROOMS {
        bigint room_id PK
        bigint building_id FK
        varchar room_number "unique per building"
        int floor_number
        int capacity
        text description
    }
    EQUIPMENT {
        bigint equipment_id PK
        bigint room_id FK
        varchar equipment_name
        varchar asset_code UK
        date installation_date
        varchar condition
        text description
        datetime created_at
    }
    CATEGORIES {
        bigint category_id PK
        varchar category_name UK
        varchar description
        bool is_active
    }
    MAINTENANCE_REQUESTS {
        bigint request_id PK
        bigint student_id FK
        bigint room_id FK
        bigint category_id FK
        bigint equipment_id FK "nullable"
        varchar title
        text description
        bool safety_hazard
        varchar severity
        varchar priority
        varchar status
        datetime created_at
        datetime updated_at
        datetime closed_at "only when closed"
    }
    WORK_ORDERS {
        bigint work_order_id PK
        bigint request_id FK
        bigint technician_id FK
        bigint assigned_by_id FK
        text repair_notes
        varchar status
        datetime assigned_at
        datetime started_at
        datetime completed_at
    }
    ATTACHMENTS {
        bigint attachment_id PK
        bigint request_id FK "one of these two"
        bigint work_order_id FK "one of these two"
        bigint uploaded_by_id FK
        varchar file_name
        varchar file_path
        varchar file_type
        int file_size
        datetime uploaded_at
    }
    STATUS_HISTORY {
        bigint history_id PK
        bigint request_id FK
        bigint changed_by_id FK
        varchar old_status
        varchar new_status
        text remarks
        datetime changed_at
    }
    PREVENTIVE_MAINTENANCE {
        bigint schedule_id PK
        bigint equipment_id FK
        bigint technician_id FK
        bigint created_by_id FK
        varchar activity_name
        text description
        date scheduled_date
        int interval_days "empty = once"
        varchar status
        text inspection_notes
        datetime completed_at
    }
    FEEDBACK {
        bigint feedback_id PK
        bigint request_id FK, UK
        int rating "1 to 5"
        text comment
        datetime created_at
    }
```

A user's `student_id` is the university number. `maintenance_requests.student_id` is the foreign key to `users.user_id`.

## Normalization

The schema is designed toward third normal form:

- **1NF:** every column holds one value. Photos, work orders and status changes are separate rows, not lists.
- **2NF:** every table has a single-column primary key, so no column can depend on part of a key.
- **3NF:** names and descriptions are stored once. A room does not repeat its building's name, and a work order does not repeat the request's title or student.

Values that can be calculated are not stored: overdue status, dashboard totals, average ratings and record counts.

### Intentional redundancy

| Redundancy | Why it is kept | Integrity rule |
|---|---|---|
| `maintenance_requests.room_id` together with `equipment_id`, although equipment also has a room | Equipment can be moved later. The request must keep the place where the problem was reported. | When a student creates a request, or changes its room or equipment, the equipment must be in the selected room. Moving equipment later never changes old requests. |
| `maintenance_requests.priority`, although it can be calculated from severity and hazard | An administrator may override it. | The server sets it from the rules. Only an administrator can choose another value, and each override is written to the history. |
| `maintenance_requests.status`, although the newest history row also shows it | Lists and dashboards filter by it constantly. | Status only changes in `maintenance/services.py`, which saves the status and the history row in one transaction. |
| `work_orders.status` next to the request status | They describe different things: one assignment and the whole request. | `work_orders/services.py` changes both in one transaction. |
| `maintenance_requests.closed_at`, also visible in the history | Used for the average resolution time. | A CHECK constraint allows it only when the status is Closed, and requires it then. |
| `attachments.file_type` and `file_size`, also available from the file | Avoids opening files to show a list. | Written once from the verified upload and never edited. |

## Constraints enforced by the database

| Rule | Constraint |
|---|---|
| Unique email, student ID, building name, asset code, category name | UNIQUE. Emails are stored in lower case and asset codes in upper case. |
| Room number is unique within a building | `uq_room_number_per_building` |
| One active work order per request | `uq_one_active_work_order`, a partial UNIQUE index for status assigned or in progress |
| One feedback per request | UNIQUE on `feedback.request_id` |
| The same open inspection cannot be scheduled twice for one day | `uq_preventive_open_activity`, partial UNIQUE |
| Role, status, severity, priority and condition have valid values | CHECK |
| Students have a student ID, other roles do not | `ck_user_student_id_matches_role` |
| Rating between 1 and 5; interval, floors and floor number at least 1 | CHECK |
| A photo belongs to a request **or** a work order | `ck_attachment_exactly_one_parent` |
| Completion dates match the status | `ck_request_closed_at_matches_status`, `ck_work_order_completed_at`, `ck_preventive_completed_at` |

Every foreign key uses `PROTECT`: a record that others refer to cannot be deleted, so history never disappears.

Rules that compare several tables, such as "the floor exists in this building" or "the technician has the technician role", are checked by the API because SQLite CHECK constraints cannot read other tables.

## Indexes

Besides primary keys, unique columns and foreign keys, there are indexes for the common filters: users by role and active state, equipment by condition, requests by status and priority, by student and status and by creation date, work orders by technician and status, history by request and time, and preventive activities by status and date and by technician and status.

## Concurrency

Transactions start in SQLite's `IMMEDIATE` mode, so the write lock is taken before the rules are checked. Two administrators assigning the same request at the same moment are handled one after the other; the second receives 409.

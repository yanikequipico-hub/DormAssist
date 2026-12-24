# Test report

| | |
|---|---|
| Date of the final run | 23 December 2026 |
| Environment | Windows 11, Python 3.15.2, Django 6.1.4, Node.js 24.16.0 |
| Executed by | Claude Code (AI coding assistant) during development |
| Automated backend tests | **70 run, 70 passed** (12 unit and database tests, 58 API and command tests) |
| API collection | **74 requests, 74 passed**, covering all 62 operations |

The project team should repeat the tests before submission and record its own results. Commands are in the [README](../README.md#testing).

## Functional test cases

Each case is an automated test in `backend/tests/`. "Actual" describes what the test checked in the final run.

| # | Case | Expected result | Actual result | Status | Test |
|---|---|---|---|---|---|
| 1 | Student registration | 201; student role; password stored as a bcrypt hash and not returned | As expected | Pass | `test_student_can_register_with_hashed_password` |
| 2 | Registration with a duplicate email or ID, or a weak password | 400 | As expected | Pass | `test_duplicates_and_weak_passwords_are_rejected` |
| 3 | Registration that sends `role: administrator` | The role is ignored; a student is created | As expected | Pass | `test_privileged_fields_from_the_client_are_ignored` |
| 4 | Login | Tokens are returned and work | As expected | Pass | `test_login_returns_working_tokens` |
| 5 | Invalid credentials | 401 | As expected | Pass | `test_invalid_credentials` |
| 6 | Access without a token | 401 | As expected | Pass | `test_protected_endpoints_require_a_token` |
| 7 | Role-based permissions | Only administrators manage users | As expected | Pass | `test_only_administrators_manage_users` |
| 8 | Opening another student's request | 404 | As expected | Pass | `test_students_cannot_reach_each_others_requests` |
| 9 | Request creation | 201; Pending; priority set by the server | As expected | Pass | `test_new_request_is_pending_with_calculated_priority` |
| 10 | Editing a pending request | Changes saved; priority recalculated | As expected | Pass | `test_editing_a_pending_request_recalculates_priority` |
| 11 | Cancelling a pending request | Cancelled, with a history row | As expected | Pass | `test_cancelling_a_pending_request_is_recorded` |
| 12 | Editing or cancelling after assignment | 409 | As expected | Pass | `test_assigned_request_cannot_be_edited_or_cancelled_by_student` |
| 13 | Automatic priority | Hazard is Urgent; otherwise priority follows severity | As expected | Pass | `test_safety_hazard_is_always_urgent`, `test_severity_maps_to_priority` |
| 14 | Technician assignment | Only administrators assign, and only active technicians | As expected | Pass | `test_only_administrators_assign`, `test_only_active_technicians_can_be_assigned` |
| 15 | Second active work order | 409 from the API; also refused by the database | As expected | Pass | `test_duplicate_active_work_order_is_rejected`, `test_second_active_work_order_is_rejected_by_the_database` |
| 16 | Repair progress | Notes only after the start; status recorded | As expected | Pass | `test_progress_updates` |
| 17 | Repair completion | Notes required; a second completion gives 409 | As expected | Pass | `test_completion_requires_notes_and_happens_once` |
| 18 | Student verification | Only the owner, only while Awaiting Verification | As expected | Pass | `test_only_the_student_verifies_and_only_when_awaiting` |
| 19 | Reopening | A reason is required; the request becomes Reopened | As expected | Pass | `test_rejection_needs_a_reason_and_reopens` |
| 20 | Feedback | Once, after closing, rating 1 to 5 | As expected | Pass | `test_feedback_rules` |
| 21 | Building, room and equipment CRUD | Create, read, update and delete work | As expected | Pass | `test_building_room_and_equipment_crud` |
| 22 | Preventive maintenance | Completion creates exactly one next activity | As expected | Pass | `test_recurring_completion_creates_exactly_one_next_activity` |
| 23 | Invalid uploads | 400 | As expected | Pass | `test_invalid_files_are_rejected` |
| 24 | Suspended user | Access and login refused at once | As expected | Pass | `test_suspended_user_loses_access_immediately` |
| 25 | Whole workflow, submission to closing | Every status change is in the history | As expected | Pass | `test_complete_workflow_is_recorded` |
| 26 | Malformed input | 400 or 404, never a server error | As expected | Pass | `test_malformed_input_is_rejected_cleanly` |

The other tests cover password change, token reuse, login limits, reassignment, photo limits, dashboards, filters, delete protection and the demo data command.

## Unit tests

`backend/tests/test_units.py` has 12 tests: priority rules (2), status transitions (1), recurrence dates (2), file name cleaning (1) and database constraints (6).

## Browser checks

Carried out by the same assistant in a Chromium browser against both running servers, during development. After the corrections listed below, all gave the expected result.

| Area | Checked |
|---|---|
| Student | Registration, login errors, new request with photo, edit, reject with reason, confirm, feedback, profile, password change |
| Technician | Start repair, notes, evidence, completion, inspection completion |
| Administrator | Assign, reassign, priority override, facilities, categories, users, schedules, analytics filter |
| Access | A student opening an administrator page is sent back; another student's request is not shown; the session survives a reload |
| Phone width (375 px) | Main pages of all three roles have no sideways scrolling |

## Problems found and corrected

| Problem | Correction |
|---|---|
| Login, logout and photo addresses did not handle malformed input safely | Input is validated first; test 26 was added |
| Field errors stayed visible after the value was corrected | Errors clear when the field changes |
| The monthly chart showed zeros for months outside the period filter | The chart no longer uses that filter |
| Technical duplicate and "not found" messages | Replaced with readable messages |

## Not tested

- Firefox, Safari and real phones.
- Screen readers and complete keyboard-only use.
- Load or performance with many simultaneous users.
- The Postman application itself. The collection's requests and checks were run by a script that reads the same file.
- Automated tests for the frontend; it was checked in the browser only.

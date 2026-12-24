/** Labels and number/date formatting shared by all pages. */
export const REQUEST_STATUS = {
  pending: 'Pending',
  assigned: 'Assigned',
  in_progress: 'In Progress',
  awaiting_verification: 'Awaiting Verification',
  closed: 'Closed',
  reopened: 'Reopened',
  cancelled: 'Cancelled',
}
export const WORK_ORDER_STATUS = {
  assigned: 'Assigned',
  in_progress: 'In Progress',
  completed: 'Completed',
  reassigned: 'Reassigned',
}
export const PRIORITY = { low: 'Low', medium: 'Medium', high: 'High', urgent: 'Urgent' }
export const CONDITION = {
  operational: 'Operational',
  needs_maintenance: 'Needs Maintenance',
  under_repair: 'Under Repair',
  out_of_service: 'Out of Service',
}
export const ROLE = { student: 'Student', technician: 'Technician', administrator: 'Administrator' }

/** Every status label used by StatusBadge. */
export const STATUS_LABELS = {
  ...REQUEST_STATUS,
  ...WORK_ORDER_STATUS,
  ...CONDITION,
  scheduled: 'Scheduled',
  overdue: 'Overdue',
  active: 'Active',
  inactive: 'Inactive',
  suspended: 'Suspended',
}

export const toOptions = (labels) => Object.entries(labels).map(([value, label]) => ({ value, label }))

const dateFormat = new Intl.DateTimeFormat('en-GB', { day: 'numeric', month: 'short', year: 'numeric' })
const dateTimeFormat = new Intl.DateTimeFormat('en-GB', {
  day: 'numeric', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit',
})

/** Accepts "2026-05-01" (read as a local date) or a full timestamp. */
export function formatDate(value) {
  if (!value) return '–'
  return dateFormat.format(new Date(value.length === 10 ? `${value}T00:00:00` : value))
}

export const formatDateTime = (value) => (value ? dateTimeFormat.format(new Date(value)) : '–')

export function formatHours(hours) {
  if (hours === null || hours === undefined) return '–'
  return hours < 48 ? `${hours} h` : `${(hours / 24).toFixed(1)} days`
}

export function formatMonth(value) {
  return new Intl.DateTimeFormat('en-GB', { month: 'short' }).format(new Date(`${value}-01T00:00:00`))
}

export const formatSize = (bytes) =>
  bytes < 1024 * 1024 ? `${Math.max(1, Math.round(bytes / 1024))} KB` : `${(bytes / 1024 / 1024).toFixed(1)} MB`

export const roomLabel = (room) => (room ? `${room.building_name}, Room ${room.room_number}` : '–')

export function todayIso() {
  const now = new Date()
  const pad = (number) => String(number).padStart(2, '0')
  return `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`
}

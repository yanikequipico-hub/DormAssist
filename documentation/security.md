# Security

## Measures in place

| Area | Measure |
|---|---|
| Passwords | Stored as bcrypt hashes (12 rounds) with SHA-256 pre-hashing. Never returned by the API. Minimum 8 characters; common, numeric-only and personal passwords are refused. |
| Tokens | Access tokens last 15 minutes. Refresh tokens last 1 day, work once, and are revoked at logout, suspension and password change. |
| Login | 20 attempts per minute per address. The same message is shown for an unknown email and a wrong password. |
| Permissions | Checked by the API on every call. Owner, status, priority and registration role are never taken from the client. |
| Private records | A user who may not see a record receives 404, the same as for a missing record. |
| Uploads | Size is limited and the image is fully decoded, so a renamed file is refused. Files get random names and are served only through an endpoint that checks access. |
| Database access | Django ORM only; no SQL is built from user input. |
| Browser | Vue escapes all displayed text. CORS allows only the local frontend address. |
| Secrets | The secret key is in `backend/.env`, which Git ignores. The backend does not start without it. |

## Remaining limitations of the local demonstration

- **No HTTPS.** Passwords and tokens travel unencrypted, which is acceptable only on the same computer.
- **Development servers.** `runserver` and `vite` are not made for public use, and `DJANGO_DEBUG=True` shows error details.
- **Public demo passwords.** They are printed in the README. Never use the demo data on a shared server.
- **Refresh token in `sessionStorage`.** It disappears when the tab closes, but a script injected into the page could read it. An HttpOnly cookie would be safer in production.
- **Access tokens after logout.** A copied access token keeps working for up to 15 minutes after logout or a password change. Suspension takes effect at once.
- **Attempt limits are kept in memory.** They restart with the server and are not shared between server processes.
- **No email service.** Email addresses are not confirmed and there is no "forgot password" link. An administrator can set a new password for students and technicians.
- **Registration reveals existing accounts,** because it reports that an email address or student ID is already used.
- **Student IDs are not checked** against university records.
- **Photos keep their metadata,** which can include the location where they were taken. They are not scanned for malware or encrypted.
- **SQLite** has no user accounts of its own. Anyone who can read `db.sqlite3` can read its data, except the passwords, which are hashed.

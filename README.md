# DormAssist

**Smart Dormitory Maintenance and Facility Management System**

DormAssist is a web application for reporting and repairing problems in student dormitories. Students report a problem and follow its progress, administrators assign technicians, technicians record their repairs, and the student confirms the result. Administrators also manage buildings, equipment, user accounts and regular inspections, and see statistics.

It was made for the Software Project Training course and runs on a local computer.

**Team:** Arsenio Gove, Dulce Langa, Mayra Nicolau, Yanik Quipico

**Repository:** <https://github.com/yanikequipico-hub/DormAssist>

**More documentation:** [Database and ERD](documentation/database.md) · [REST API](documentation/api.md) · [Business rules](documentation/business-rules.md) · [Security](documentation/security.md) · [Test report](documentation/test-report.md)

## Main functions

- **Accounts:** registration, login, profile, three roles, suspension
- **Facilities:** buildings, rooms, equipment and its maintenance history
- **Requests:** reports with photos, automatic priority, search and filters, full status history
- **Work orders:** assignment, reassignment, repair notes and evidence
- **Preventive maintenance:** single and repeating inspections, overdue list
- **Verification and feedback:** confirm or reopen a repair, 1 to 5 star rating
- **Dashboards:** one for each role, plus analytics for administrators

## Technology

| Part | Used |
|---|---|
| Frontend | Vue 3, Vue Router, Vite, JavaScript, HTML5, custom CSS, native Fetch |
| Backend | Python, Django 6.1, Django REST Framework, Simple JWT, bcrypt, Pillow |
| Database | SQLite through the Django ORM |
| Tools | PyCharm, Git, Postman |

**Versions.** Python 3.12 or newer (tested with 3.15.2). Node.js 20.19 or newer in the 20 series, or 22.12 and newer (tested with 24.16.0).

## Architecture

```mermaid
flowchart LR
    B["Browser<br/>Vue 3 application<br/>localhost:5173"] -- "JSON over HTTP<br/>with JWT" --> A["Django REST API<br/>localhost:8000/api"]
    A --> S["Business rules<br/>services.py"]
    S --> D[("SQLite<br/>db.sqlite3")]
    A --> M["Private photos<br/>backend/media"]
```

The frontend only talks to the REST API. Views check the role and input, `services.py` applies the business rules inside a database transaction, and models hold the constraints.

```text
DMRS/
├── backend/
│   ├── config/          Settings, URLs, error format, filters, pagination
│   ├── accounts/        Users, login, permissions, demo data command
│   ├── facilities/      Buildings, rooms, equipment
│   ├── maintenance/     Requests, categories, photos, status history
│   ├── work_orders/     Assignment and repairs
│   ├── preventive/      Scheduled inspections
│   ├── feedback/        Ratings
│   ├── dashboard/       Statistics
│   ├── tests/           Automated tests
│   ├── media/           Uploaded photos (not in Git)
│   ├── .env.example     Settings template
│   ├── manage.py
│   └── requirements.txt
├── frontend/
│   └── src/
│       ├── assets/      Styles
│       ├── components/  Reusable parts
│       ├── layouts/     Page frames
│       ├── router/      Routes and role checks
│       ├── services/    API client, session, shared logic
│       └── views/       Pages for each role
└── documentation/       ERD, API, rules, security, test report, Postman
```

## Installation

Get the project from GitHub, or skip this if you already have the folder. The repository is private, so you need access to it.

```powershell
git clone https://github.com/yanikequipico-hub/DormAssist.git
```

Open the project folder in PyCharm and use the **Terminal** tab. The commands are for Windows PowerShell and start in the project folder.

**1. Create and activate the virtual environment.** Skip the first line if a `.venv` folder already exists.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**2. Install the backend packages.**

```powershell
cd backend
python -m pip install -r requirements.txt
```

**3. Create the settings file.** Skip this step if `backend\.env` already exists.

```powershell
Copy-Item .env.example .env
python -c "import secrets; print(secrets.token_urlsafe(50))"
```

Open `backend\.env` and paste the printed text after `DJANGO_SECRET_KEY=`.

**4. Create the database and the demo data.**

```powershell
python manage.py migrate
python manage.py seed_demo
```

`seed_demo` can be run again; it does not add the same records twice.

**5. Install the frontend packages.**

```powershell
cd ..\frontend
npm install
```

## Running

Use two terminals, both starting in the project folder.

**Terminal 1, backend:**

```powershell
.\.venv\Scripts\Activate.ps1
cd backend
python manage.py runserver localhost:8000
```

**Terminal 2, frontend:**

```powershell
cd frontend
npm run dev
```

Open <http://localhost:5173>. Press `Ctrl+C` in a terminal to stop its server.

`http://localhost:8000/` itself shows "Page not found". That is normal: the backend only answers addresses under `/api/`.

## Demo accounts (local development credentials)

> **Local development credentials. Do not use in production.** All accounts below are invented and their passwords are written in this repository. Never use them, or the `seed_demo` command, on a shared, public or production server.

| Role | Email | Password |
|---|---|---|
| Administrator | `admin@dormassist.test` | `Admin#Dorm26` |
| Technician | `marcus.reed@dormassist.test` | `Tech#Dorm26` |
| Technician | `lin.tao@dormassist.test` | `Tech#Dorm26` |
| Technician | `samuel.okoro@dormassist.test` | `Tech#Dorm26` |
| Student | `amelia.stone@dormassist.test` | `Student#Dorm26` |
| Student | `daniel.cruz@dormassist.test` | `Student#Dorm26` |
| Student | `priya.nair@dormassist.test` | `Student#Dorm26` |
| Student | `jonas.weber@dormassist.test` | `Student#Dorm26` |
| Student | `chloe.martin@dormassist.test` | `Student#Dorm26` |

To demonstrate the whole workflow, open three separate browser tabs and sign in as a different role in each. Open new tabs instead of duplicating one, because a duplicated tab shares its login.

To create your own administrator, run this in `backend`:

```powershell
python manage.py createsuperuser
```

## API

The API has 62 operations under `http://localhost:8000/api`. See the [REST API specification](documentation/api.md) for paths, roles, input, filters and errors. A Postman collection with all operations is in `documentation/postman/`.

## Testing

Run in `backend` with the virtual environment active:

```powershell
python manage.py test
```

The 70 tests use a temporary database, so your data is not changed. Useful extra commands:

```powershell
python manage.py test tests.test_units
python manage.py test -v 2
python manage.py check
```

To check that the frontend builds, run `npm run build` in `frontend`. Results are in the [test report](documentation/test-report.md).

## Git workflow

The project is a Git repository, hosted at <https://github.com/yanikequipico-hub/DormAssist>. The default branch is `main`. On Windows, Git comes from [Git for Windows](https://git-scm.com/download/win).

Run `git status` before every commit and check that `.env`, `db.sqlite3`, `.venv` and `node_modules` are **not** listed; `.gitignore` excludes them.

- Keep `main` working. Make each change in a branch such as `feature/feedback-filter` or `fix/room-validation`.
- Commit small, complete changes with a clear message, for example `Add floor check to room form`.
- Run the tests, then have another member review the change before merging it.
- Each member commits their own work under their own name. The course asks for at least 20 meaningful commits; these must come from real work, not be invented afterwards.

## Troubleshooting

| Problem | Solution |
|---|---|
| `Activate.ps1 cannot be loaded` | Run `Set-ExecutionPolicy -Scope Process RemoteSigned` in that terminal and try again. |
| `npm.ps1 cannot be loaded` | Use the same command, or type `npm.cmd` instead of `npm`. |
| `No module named django` | The virtual environment is not active. Repeat step 1, then step 2. |
| `DJANGO_SECRET_KEY is not set` | Do step 3 of the installation. |
| `no such table` | Run `python manage.py migrate` in `backend`. |
| "The server cannot be reached" in the browser | Start the backend. Open the site at `localhost:5173`, which the backend allows. |
| Port 5173 or 8000 is in use | Stop the other program or the old terminal. |
| "Request was throttled" at login | Too many attempts. Wait one minute. |
| Demo password does not work | It was changed in the application. Reset the database. |
| Reset the database | **This deletes all records.** Stop the backend, delete `backend\db.sqlite3` and the files in `backend\media\attachments`, then repeat step 4. |

## Known limitations

- Made for local use, without HTTPS or a production server. See [Security](documentation/security.md) for the full list.
- No email or push notifications; users see changes when a page loads.
- No "forgot password" function. An administrator can set a new password for a student or technician.
- SQLite allows one write at a time. This is enough for a demonstration, not for a large university.
- The interface is in English only, and has no automated frontend tests.
- Dates use the time zone in `DJANGO_TIME_ZONE` on the server; the browser shows times in the computer's own time zone.

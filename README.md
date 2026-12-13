# Employee Leave Management System

A full-stack Employee Leave Management System developed using
two independently runnable Flask applications: a REST API and
a web client.

The application provides secure authentication, role-based
authorization, employee leave management, administrator
approval workflows, server-side sessions, AJAX-driven
interfaces, caching, structured logging and automated testing.

## Features

### Employee

- Secure login and logout.
- Personal leave-request dashboard and status summary.
- Create, view, edit and cancel leave requests.
- Edit or cancel requests only while Pending.
- View administrator decisions and comments.
- Filter requests by status and date range.
- Dynamic updates using jQuery AJAX.

### Administrator

- View all employee leave requests.
- Filter by employee, status and date range.
- View individual employee leave history.
- Approve or reject Pending requests.
- Add optional administrator comments.
- Prevent modification of previously decided requests.

## Architecture

The system follows a separated client-server architecture.

```text
Browser
   |
   | HTML, Bootstrap, jQuery AJAX
   | Session cookie and CSRF token
   v
Flask Client Application (Port 5000)
   |
   | HTTP requests with Bearer JWT
   v
Flask REST API (Port 5001)
   |
   | SQLAlchemy ORM
   v
SQLite Database
```

The browser communicates only with the Flask Client.
The Client communicates with the REST API using HTTP requests.

JWT access tokens are stored in server-side sessions and are
never exposed to browser JavaScript.

The API is the authoritative security boundary for
authentication, role-based permissions and record ownership.

## Technology Stack

| Layer | Technology |
|---|---|
| Language | Python 3.12 |
| Backend | Flask |
| Database | SQLite |
| ORM | Flask-SQLAlchemy |
| Migrations | Flask-Migrate / Alembic |
| Authentication | Flask-JWT-Extended |
| Password hashing | Werkzeug |
| Server-side sessions | Flask-Session / CacheLib |
| CSRF protection | Flask-WTF |
| API communication | Requests |
| Frontend | Jinja2, HTML, CSS, Bootstrap 5 |
| AJAX | jQuery |
| Caching | Flask-Caching / SimpleCache |
| Logging | Python logging |
| Testing | pytest, pytest-flask |
| API verification | Postman |
| Version control | Git and GitHub |

## Project Structure

```text
employee-leave-management-system/
├── api_app/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── config.py
│   │   ├── extensions.py
│   │   ├── models.py
│   │   ├── commands.py
│   │   ├── routes/
│   │   ├── services/
│   │   └── utils/
│   ├── tests/
│   └── run.py
├── client_app/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── config.py
│   │   ├── extensions.py
│   │   ├── routes.py
│   │   ├── services/
│   │   ├── templates/
│   │   └── static/
│   ├── tests/
│   └── run.py
├── common/
│   └── logging_config.py
├── migrations/
├── docs/
│   └── evidence/
├── .env.example
├── .gitignore
├── pytest.ini
├── requirements.txt
└── README.md
```

## Database Design

The system contains exactly two core business tables.

### Employee

| Field | Description |
|---|---|
| id | Primary key |
| full_name | Employee name |
| email | Unique email address |
| password_hash | Secure password hash |
| role | Admin or Employee |
| is_active | Account activation status |
| created_at | Creation timestamp |

### LeaveRequest

| Field | Description |
|---|---|
| id | Primary key |
| employee_id | Foreign key referencing Employee |
| leave_type | Type of leave |
| start_date | Leave start date |
| end_date | Leave end date |
| reason | Reason for leave |
| status | Pending, Approved or Rejected |
| admin_comment | Optional administrator comment |
| created_at | Creation timestamp |

### Entity Relationship

```mermaid
erDiagram
    EMPLOYEE ||--o{ LEAVE_REQUEST : creates

    EMPLOYEE {
        int id PK
        string full_name
        string email UK
        string password_hash
        string role
        boolean is_active
        datetime created_at
    }

    LEAVE_REQUEST {
        int id PK
        int employee_id FK
        string leave_type
        date start_date
        date end_date
        text reason
        string status
        text admin_comment
        datetime created_at
    }
```

The Employee and LeaveRequest models have a bidirectional
one-to-many SQLAlchemy relationship.

Database constraints enforce unique email addresses, valid
roles, valid statuses, valid date ranges and foreign key
integrity. SQLite foreign key enforcement is enabled.

The Alembic version table is migration metadata and is not
a business entity.

## Installation and Setup

### Prerequisites

- Python 3.12 (tested with Python 3.12.10).
- Git.
- A modern web browser.
- Internet access for Bootstrap and jQuery CDN resources.
- Postman is optional for direct API verification.

No external database server, Redis or Node.js installation
is required for local execution.

### 1. Clone the Repository

```bash
git clone https://github.com/Ankita-priyadarshini/employee-leave-management-system.git
cd employee-leave-management-system
```

### 2. Create a Virtual Environment

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Linux/macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install Dependencies

```bash
python -m pip install -r requirements.txt
python -m pip check
```

The root requirements.txt contains the combined dependencies
for both Flask applications and the automated test suite.

### 4. Configure Environment Variables

Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

Linux/macOS:

```bash
cp .env.example .env
```

Generate three independent secret keys:

```bash
python -c "import secrets; print(secrets.token_hex(32)); print(secrets.token_hex(32)); print(secrets.token_hex(32))"
```

Replace the corresponding placeholders in .env with the
generated values.

| Variable | Local configuration |
|---|---|
| API_HOST | 127.0.0.1 |
| API_PORT | 5001 |
| API_SECRET_KEY | Independently generated secret |
| JWT_SECRET_KEY | Independently generated secret |
| JWT_ACCESS_TOKEN_EXPIRES | 1800 seconds |
| DATABASE_URL | sqlite:///leave_management.db |
| CLIENT_HOST | 127.0.0.1 |
| CLIENT_PORT | 5000 |
| CLIENT_SECRET_KEY | Independently generated secret |
| API_BASE_URL | http://127.0.0.1:5001 |
| SESSION_COOKIE_SECURE | False for local HTTP |
| CACHE_TYPE | SimpleCache |
| CACHE_DEFAULT_TIMEOUT | 60 seconds |
| LOG_LEVEL | INFO |

The .env file must never be committed to version control.

### 5. Initialize the Database

Run the existing database migrations:

```bash
python -m flask --app api_app.app:create_app db upgrade
```

Migration files are included in the repository. There is
no need to initialize a new migration repository.

### 6. Create Evaluation Accounts

Create an administrator:

```bash
python -m flask --app api_app.app:create_app create-user --name "Test Admin" --email admin@example.com --role Admin
```

Create two employees:

```bash
python -m flask --app api_app.app:create_app create-user --name "Employee One" --email employee1@example.com --role Employee

python -m flask --app api_app.app:create_app create-user --name "Employee Two" --email employee2@example.com --role Employee
```

The CLI securely prompts for passwords. Use passwords of at
least eight characters.

Passwords are hashed before persistence. No default
passwords or real credentials are committed.

### 7. Start the Applications

Open two terminals with the virtual environment activated.

Terminal 1:

```bash
python -m api_app.run
```

Terminal 2:

```bash
python -m client_app.run
```

| Application | URL |
|---|---|
| REST API | http://127.0.0.1:5001 |
| API health check | http://127.0.0.1:5001/api/health |
| Web Client | http://127.0.0.1:5000 |

Open the Web Client and sign in using an account created
through the CLI.

## REST API Reference

All protected endpoints require:

```text
Authorization: Bearer <access_token>
```

| Method | Endpoint | Access |
|---|---|---|
| GET | /api/health | Public |
| POST | /api/auth/login | Public |
| GET | /api/auth/me | Authenticated |
| GET | /api/leaves | Admin / Employee |
| POST | /api/leaves | Employee |
| GET | /api/leaves/{id} | Admin / Owner |
| PUT | /api/leaves/{id} | Employee owner, Pending |
| DELETE | /api/leaves/{id} | Employee owner, Pending |
| PATCH | /api/leaves/{id}/decision | Admin, Pending |

### Login Request

```json
{
    "email": "employee1@example.com",
    "password": "<your-local-password>"
}
```

A successful login returns an access token and minimum user
identity information.

### Create or Update Leave

```json
{
    "leave_type": "Casual",
    "start_date": "2027-04-10",
    "end_date": "2027-04-12",
    "reason": "Personal work"
}
```

### Administrator Decision

```json
{
    "status": "Approved",
    "admin_comment": "Leave approved."
}
```

### Supported Filters

| Parameter | Purpose |
|---|---|
| status | Filter by leave status |
| employee_id | Filter by employee; Admin only |
| start_date | Beginning of overlapping date range |
| end_date | End of overlapping date range |

Example:

```text
GET /api/leaves?status=Pending
```

### HTTP Status Codes

| Code | Meaning |
|---|---|
| 200 | Successful operation |
| 201 | Leave created |
| 400 | Invalid input or business rule violation |
| 401 | Missing, invalid or expired authentication |
| 403 | Insufficient permissions |
| 404 | Unknown or inaccessible resource |
| 405 | Unsupported HTTP method |
| 413 | Request payload too large |
| 500 | Unexpected application error |

Responses use consistent JSON structures with success,
message, data and validation errors where applicable.

## Client Routes

| Method | Route | Purpose |
|---|---|---|
| GET | / | Entry point |
| GET | /login | Login page |
| GET | /dashboard | Protected role-aware dashboard |
| POST | /ajax/login | Authenticate |
| POST | /ajax/logout | Clear session |
| GET | /ajax/leaves | Load leave requests |
| POST | /ajax/leaves | Create request |
| GET | /ajax/leaves/{id} | Retrieve request |
| PUT | /ajax/leaves/{id} | Edit request |
| DELETE | /ajax/leaves/{id} | Cancel request |
| PATCH | /ajax/leaves/{id}/decision | Admin decision |

Client AJAX routes forward requests to the REST API.
The client does not directly access the database.

## Business Rules and Validation

- Employees can access only their own leave requests.
- Employees cannot approve or reject requests.
- Employees cannot inject status, employee_id or
  admin_comment through create/update operations.
- Administrators can view all requests.
- Only Pending requests can be modified, cancelled or decided.
- Approved and Rejected requests are final.
- Leave cancellation deletes the Pending record.
- Supported leave types: Casual, Sick, Annual and Other.
- Dates must use YYYY-MM-DD format.
- Start date must not exceed end date.
- Same-day leave requests are permitted.
- Reasons are required and limited to 1000 characters.
- Administrator comments are optional and limited to
  1000 characters.
- Server-side validation remains authoritative.

Leave balances, holiday calendars and overlapping-leave
restrictions are outside the required project scope.

## Authentication and Security

- Werkzeug password hashing.
- JWT authentication with a default 30-minute lifetime.
- Active-account and current-role verification.
- API-side role and ownership enforcement.
- Filesystem-backed server-side client sessions.
- Session identifier regeneration after successful login.
- HttpOnly and SameSite=Lax session cookies.
- Configurable Secure cookie attribute for HTTPS.
- CSRF protection for state-changing client requests.
- CSRF tokens included in AJAX request headers.
- Session clearing on logout and expired API authentication.
- Safe rendering of user-provided data using jQuery text().
- Parameterized SQLAlchemy ORM operations.
- Private responses protected using Cache-Control: no-store.
- Safe error messages without internal stack traces.
- Environment-based secret configuration.
- No unrestricted CORS configuration.

Logout clears the client session. Independently obtained JWTs
remain valid until expiration unless their associated account
is disabled. Distributed token revocation is outside the
current local implementation.

## API Caching

The API uses Flask-Caching with SimpleCache.

| Setting | Value |
|---|---|
| Cached endpoint | GET /api/leaves |
| Default TTL | 60 seconds |
| Cache threshold | 500 entries |
| Invalidation | Generation-based |

Cache keys include the authenticated user ID, current role,
normalized filters and cache generation.

Authentication and filter validation occur before cache access.
Login responses and authentication tokens are never cached.

The leave-list cache is invalidated after successful creation,
update, cancellation, approval or rejection.

### Demonstration

1. Authenticate as an Employee.
2. Send GET /api/leaves and observe X-Cache: MISS.
3. Repeat within 60 seconds and observe X-Cache: HIT.
4. Create or modify a leave request.
5. Repeat the list request.
6. Observe X-Cache: MISS and the updated data.
7. Repeat to observe a new cache hit.

SimpleCache is intended for single-process local execution.
A production deployment should use a shared cache backend
with an appropriate consistency strategy.

## Application Logging

Both Flask applications use reusable Python logging
configuration with console and rotating file handlers.

| Setting | Value |
|---|---|
| Default level | INFO |
| Timestamp | UTC |
| API log | logs/api.log |
| Client log | logs/client.log |
| Maximum file size | 1 MB |
| Backup count | 3 |

Logged events include application startup, authentication,
authorization denials, leave activity, cache operations,
logout, CSRF failures and unexpected errors.

Business activity is logged by the API with actor and
request identifiers.

Unexpected exceptions preserve traceback locations and
exception types while omitting raw exception messages.

Passwords, password hashes, JWTs, session cookies and
secret keys must never be logged.

View logs in Windows PowerShell:

```powershell
Get-Content .\logs\api.log -Tail 40
Get-Content .\logs\client.log -Tail 30
```

Log files are excluded from version control.

## Automated Testing

Both applications have dedicated pytest test suites.

Tests run without starting either development server.

The API tests use isolated in-memory SQLite databases,
reusable fixtures and predictable synthetic accounts.

Client tests use temporary server-side session storage and
mock the HTTP transport to verify client behavior independently.

Core API CRUD, persistence and authorization operations
are exercised against the actual test database.

### Run All Tests

```bash
python -m pytest -q
```

### Detailed Test Output

```bash
python -m pytest -v
```

### Run Individual Application Tests

```bash
python -m pytest api_app/tests -q
python -m pytest client_app/tests -q
```

### Verified Test Results

| Category | Passed |
|---|---:|
| Database models | 9 |
| Authentication | 20 |
| CRUD and validation | 33 |
| Permissions and business rules | 43 |
| Caching | 14 |
| Logging and error handling | 13 |
| Client routes, sessions and security | 29 |
| Total | 161 |

Latest verified execution:

```text
161 passed in 77.30s (0:01:17)
```

Environment: Windows, Python 3.12.10.

The suite covers positive and negative scenarios,
authentication, logout, ownership, role enforcement,
validation, database integrity, cache invalidation,
logging, CSRF and client error handling.

Browser AJAX workflows have also been manually exercised.

## Demonstration and Evidence

Screenshots are available in the docs/evidence/ directory.

The evaluation workflow includes:

1. Initialize the database and verify both related tables.
2. Start the API and separate Flask Client.
3. Log in as an Employee.
4. Create a leave and observe its AJAX-driven appearance.
5. Edit or cancel a Pending request.
6. Demonstrate denial of cross-employee access.
7. Log in as Admin and review employee requests.
8. Approve or reject a Pending request.
9. Verify the updated status from the Employee dashboard.
10. Demonstrate logout and protected-route enforcement.
11. Demonstrate cache hits and mutation invalidation.
12. Inspect structured application logs.
13. Execute the automated test suite.

## Version Control

The project uses two Git branches:

- development: incremental implementation and testing.
- main: finalized submission-ready implementation.

Development milestones are recorded through meaningful
Git commits.

Generated databases, virtual environments, session files,
environment secrets, logs and test caches are excluded
from version control.

## Deployment Considerations

The provided configuration is intended for local classroom
evaluation using Flask development servers.

Production deployment should use HTTPS, secure cookies,
a production WSGI server, shared session/cache storage,
appropriate rate limiting and managed secret configuration.

## Project Status

The required Flask API and Client functionality has been
implemented and tested, including database migrations,
authentication, leave management, administrator workflows,
AJAX integration, server-side sessions, CSRF protection,
caching, logging and automated tests.

## Author

Ankita Priyadarshini

Flask Full-Stack Graded Assignment

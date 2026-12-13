# Employee Leave Management System

A secure, database-driven full-stack application for managing employee leave requests, developed using Flask REST APIs and a separate Flask client application.

## Project Overview

The system enables employees to submit, view, edit and cancel eligible leave requests. Administrators can view organization-wide leave requests and approve or reject pending requests.

## Planned Architecture

Browser → Flask Client Application → Flask REST API → SQLite Database

The client application communicates with the REST API through server-side HTTP requests. Browser interactions use jQuery AJAX.

## Technology Stack

- Python 3.12
- Flask
- Flask-SQLAlchemy
- Flask-Migrate
- SQLite
- Flask-JWT-Extended
- Flask-Session
- Flask-WTF
- Flask-Caching
- HTML, CSS, Bootstrap and jQuery
- pytest
- Git and GitHub

## Prerequisites

- Python 3.12
- Git
- A web browser
- Postman (optional, for manual API testing)

## Local Environment Setup

### Create a virtual environment

```powershell
python -m venv .venv
```

### Activate the virtual environment on Windows

```powershell
.\.venv\Scripts\Activate.ps1
```

### Install dependencies

```powershell
python -m pip install -r requirements.txt
```

### Configure environment variables

```powershell
Copy-Item .env.example .env
```

Replace the placeholder secret keys in `.env` with independently generated secure random values.

Never commit the `.env` file or real credentials.

## Planned Application Ports

| Application | URL |
|-------------|-----|
| Flask Client | http://127.0.0.1:5000 |
| Flask REST API | http://127.0.0.1:5001 |

Local HTTP is intended for development only. HTTPS must be used for deployment.

## Branching Strategy

- `main`: Stable, verified implementation.
- `development`: Active development and testing.

All implementation changes are committed to the development branch and merged into main after final verification.

## Development Status

The Flask REST API implementation is complete for the
required backend functionality, including database models,
migrations, authentication, leave management, role-based
authorization, ownership enforcement, validation, caching,
structured logging and error handling.

The backend has been verified through automated tests and
manual Postman integration checks.

The separate Flask Client application, server-side sessions,
CSRF protection, employee and administrator interfaces,
jQuery AJAX integration and final end-to-end verification
are the next development milestones.

## Database Design

The application uses SQLite for local development and SQLAlchemy
for object-relational mapping.

### Core Business Tables

- `employees`: Stores employee identity, hashed passwords, roles,
  account status and creation timestamps.
- `leave_requests`: Stores leave details, employee references,
  request status and administrator comments.

The tables implement a bidirectional one-to-many relationship.
Each employee can have multiple leave requests, while each leave
request belongs to exactly one employee.

### Database Integrity

- Unique employee email addresses.
- Required fields enforced through NOT NULL constraints.
- Valid roles restricted to Admin and Employee.
- Valid leave statuses restricted to Pending, Approved and Rejected.
- Start date must not exceed end date.
- SQLite foreign key enforcement enabled for every connection.
- Employee deletion restricted when associated leave requests exist.
- Passwords hashed using Werkzeug security utilities.

## Database Initialization

Database migrations are maintained using Flask-Migrate and Alembic.

Apply the committed migrations:

```powershell
python -m flask --app api_app.app:create_app db upgrade
```

The local database is created inside the `instance/` directory.

The `alembic_version` table is used internally for migration tracking
and is not a core business table.

### Creating an Administrator Account

```powershell
python -m flask --app api_app.app:create_app create-user --role Admin
```

Enter the full name, email address and password when prompted.

### Creating Employee Accounts

```powershell
python -m flask --app api_app.app:create_app create-user --role Employee
```

Create at least two employee accounts to demonstrate ownership
restrictions during evaluation.

Passwords are entered interactively and stored only as secure hashes.
Real credentials must never be committed to version control.

## Running the REST API

From the project root, with the virtual environment activated:

```powershell
python -m api_app.run
```

The API runs at `http://127.0.0.1:5001` by default.

### Health Check

| Method | Endpoint | Access |
|--------|----------|--------|
| GET | `/api/health` | Public |

Expected response:

```json
{
  "service": "employee-leave-api",
  "status": "ok"
}
```

## Automated Testing

The project uses pytest and Flask's test client.

Tests use an isolated in-memory SQLite database and reusable
fixtures. The development database is not used during test execution.

Run all available tests:

```powershell
python -m pytest -v
```

Run database model tests:

```powershell
python -m pytest -v api_app/tests/test_models.py
```

Run tests with concise output:

```powershell
python -m pytest -q
```

Database test coverage includes:

- Database schema and foreign key enforcement.
- Password hashing and verification.
- Bidirectional employee-leave relationships.
- Duplicate email rejection.
- Invalid employee role rejection.
- Invalid foreign key rejection.
- Invalid leave date range rejection.
- Invalid leave status rejection.
- Restricted employee deletion.


## Authentication and Authorization

The REST API uses JSON Web Tokens (JWT) for authentication
and database-backed role-based authorization.

### Authentication Features

- Email and password-based login.
- Email normalization before authentication.
- Secure password verification using Werkzeug.
- Generic error messages for invalid credentials.
- Inactive account authentication restrictions.
- JWT access tokens with a 30-minute expiration period.
- Authentication checks for protected endpoints.
- Current account status and role retrieved from the database.
- Reusable authentication and role-based authorization decorators.
- Controlled JSON responses for missing, invalid and expired tokens.
- Cache-Control: no-store for successful authentication responses.

### Authentication Endpoints

| Method | Endpoint | Access | Description |
|--------|----------|--------|-------------|
| POST | `/api/auth/login` | Public | Authenticate and issue a JWT |
| GET | `/api/auth/me` | Authenticated | Retrieve current user details |

### Login Request

```json
{
    "email": "employee1@example.com",
    "password": "YOUR_LOCAL_PASSWORD"
}
```

A successful login returns HTTP 200 with an access token
and minimal user identity information.

Protected API requests require the following HTTP header:

```http
Authorization: Bearer YOUR_ACCESS_TOKEN
```

### API Response Format

Successful business API responses contain a `success` flag
and, where applicable, `data` and `message` fields.

Error responses contain a `success` flag set to false,
a descriptive message and optional field-level validation errors.

### HTTP Status Codes

| Status Code | Meaning |
|-------------|---------|
| 200 | Successful request |
| 400 | Invalid request or validation failure |
| 401 | Missing or invalid authentication |
| 403 | Insufficient permissions |
| 404 | Resource not found |
| 405 | HTTP method not allowed |
| 500 | Unexpected server error |

### Authentication Test Coverage

- Successful Employee and Admin login.
- Email normalization.
- Incorrect credentials and nonexistent accounts.
- Missing and invalid request fields.
- Malformed JSON requests.
- Inactive account restrictions.
- Authenticated user retrieval.
- Missing, invalid and expired JWT rejection.
- Account deactivation after token issuance.
- Database-backed role verification.
- Consistent JSON error responses.

Run authentication tests:

```powershell
python -m pytest -v api_app/tests/test_auth.py
```

### Current Automated Test Results

| Test Category | Passed |
|---------------|--------|
| Database models | 9 |
| Authentication | 20 |
| Total | 105 |

All 105 automated tests passed successfully.

Authentication endpoints were also manually verified
using Postman.


## Leave Management REST APIs

The API provides leave request management functionality with
server-side authentication, role-based authorization, ownership
enforcement and business rule validation.

### Leave Management Endpoints

| Method | Endpoint | Access | Description |
|--------|----------|--------|-------------|
| GET | `/api/leaves` | Employee / Admin | List role-scoped leave requests |
| POST | `/api/leaves` | Employee | Create a leave request |
| GET | `/api/leaves/{id}` | Owner / Admin | Retrieve leave details |
| PUT | `/api/leaves/{id}` | Employee Owner | Update a Pending request |
| DELETE | `/api/leaves/{id}` | Employee Owner | Cancel a Pending request |
| PATCH | `/api/leaves/{id}/decision` | Admin | Approve or reject a Pending request |

All leave management endpoints require a valid JWT access token.

### Employee Permissions

- Create leave requests for their own account.
- View only their own leave requests.
- Edit or cancel their own Pending requests.
- View request status and administrator comments.
- Cannot approve or reject leave requests.
- Cannot modify Approved or Rejected requests.
- Cannot override employee ID, status or admin comment
  through create or update payloads.

### Administrator Permissions

- View leave requests across all employees.
- Filter requests by status, employee and date range.
- View individual employee leave history.
- Approve or reject Pending requests.
- Optionally provide an administrator comment.
- Cannot overwrite an existing approval or rejection.
- Cannot perform employee-only mutation operations.

### Create or Update Leave Request

```json
{
    "leave_type": "Casual",
    "start_date": "2027-01-10",
    "end_date": "2027-01-12",
    "reason": "Personal work"
}
```

Supported leave types:

- Casual
- Sick
- Annual
- Other

PUT requests require all four editable fields.

### Administrator Decision

```json
{
    "status": "Approved",
    "admin_comment": "Leave request reviewed and approved."
}
```

Valid decision statuses are Approved and Rejected.
The administrator comment is optional.

### Filtering Leave Requests

| Query Parameter | Description |
|-----------------|-------------|
| `status` | Pending, Approved or Rejected |
| `employee_id` | Filter by employee ID (Admin only) |
| `start_date` | Lower date-range boundary |
| `end_date` | Upper date-range boundary |

Example:

```http
GET /api/leaves?status=Pending
```

```http
GET /api/leaves?employee_id=2
```

```http
GET /api/leaves?start_date=2027-01-01&end_date=2027-01-31
```

Date-range filtering returns requests overlapping the
specified date range. Filters can be combined.

Employee list results remain restricted to the authenticated
employee regardless of the supplied filters.

### Validation and Business Rules

- All required leave fields must be provided.
- Dates must use YYYY-MM-DD format.
- End date must be on or after the start date.
- Same-day leave requests are permitted.
- Reasons must contain 1 to 1000 characters after trimming.
- Administrator comments cannot exceed 1000 characters.
- New leave requests always have Pending status.
- Unexpected request fields are rejected.
- Employee ownership is determined from the authenticated user.
- Unauthorized cross-employee record access returns HTTP 404.
- Insufficient role permissions return HTTP 403.
- Invalid status transitions return HTTP 400.
- Cancellation deletes only Pending requests.
- Approved and Rejected requests cannot be edited or cancelled.
- No leave balance, overlap or past-date restrictions are imposed.

### Implementation Highlights

- Modular route, service and validation layers.
- SQLAlchemy-based database operations.
- Database-level employee ownership filtering.
- Eager loading of employee information for leave lists.
- Atomic conditional updates and deletes for Pending requests.
- Protection against mass-assignment vulnerabilities.
- Consistent JSON success and error responses.
- Business activity and ownership-denial logging.

### Automated Test Results

| Test Category | Passed |
|---------------|--------|
| Database models | 9 |
| Authentication | 20 |
| CRUD and validation | 33 |
| Permissions and business rules | 43 |
| Caching | 14 |
| Logging and error handling | 13 |
| Total | 132 |

All 132 backend automated tests passed successfully.

Tests use isolated databases and temporary directories
where required, without modifying development data.


Run the complete test suite:

```powershell
python -m pytest -v
```

Run CRUD and permission tests:

```powershell
python -m pytest -v api_app/tests/test_leaves_api.py api_app/tests/test_permissions.py
```

Tests use an isolated in-memory SQLite database and do not
require either Flask development server to be running.

### Manual API Verification

18 Postman integration checks were completed successfully,
covering:

- Employee and Admin authentication.
- Leave creation, retrieval, listing and updates.
- Cross-employee access restrictions.
- Unauthorized approval attempts.
- Invalid date validation.
- Administrator approval and status filtering.
- Employee visibility of administrator decisions.
- Approved request modification restrictions.
- Pending request cancellation and deletion verification.

Manual integration tests use synthetic accounts and leave
requests in the local development database.

## API Caching

The API uses Flask-Caching with SimpleCache to improve
repeated leave-list read operations.

### Cache Configuration

| Setting | Value |
|---------|-------|
| Cache backend | SimpleCache |
| Default TTL | 60 seconds |
| Cache threshold | 500 entries |
| Cached endpoint | GET /api/leaves |
| Invalidation strategy | Generation-based invalidation |

### Cache Security

- Authentication and filter validation execute before cache access.
- Cache keys include the authenticated user ID, current role,
  normalized filters and cache generation.
- Employee and Admin cache entries are isolated.
- Empty result sets are cached correctly.
- Authentication responses and JWTs are never cached.
- Private HTTP responses use Cache-Control: no-store.

### Cache Invalidation

The leave-list cache is invalidated after successful:

- Leave creation.
- Leave modification.
- Leave cancellation.
- Administrator approval.
- Administrator rejection.

Failed or unauthorized mutations do not invalidate the cache.

Generation-based invalidation makes previous cache entries
inaccessible through current cache keys. Old entries expire
automatically according to their TTL.

### Demonstrating Cache Behaviour

1. Authenticate as an Employee.
2. Send GET /api/leaves.
3. Verify the X-Cache: MISS response header.
4. Repeat the request within 60 seconds.
5. Verify X-Cache: HIT.
6. Create or update a leave request.
7. Repeat GET /api/leaves.
8. Verify X-Cache: MISS and confirm the updated data.
9. Repeat the request to verify a new cache hit.

SimpleCache is intended for single-process local execution.
A production deployment should use a shared cache backend,
such as Redis, with an appropriate consistency strategy.

## Application Logging

The API uses Python logging with a reusable logging
configuration in common/logging_config.py.

### Logging Configuration

| Setting | Value |
|---------|-------|
| Default level | INFO |
| Timestamp | UTC |
| Output | Console and rotating log file |
| API log file | logs/api.log |
| Maximum file size | 1 MB |
| Backup count | 3 |
| Encoding | UTF-8 |

### Logged Events

- Application startup.
- Successful and failed authentication.
- Missing, invalid and expired authentication tokens.
- Role-based authorization denials.
- Record ownership violations.
- Leave creation, update, cancellation, approval and rejection.
- Invalid leave status transitions.
- Cache hits, misses and invalidation.
- HTTP errors and unexpected application exceptions.

Passwords, password hashes, JWTs, session cookies and secret
keys must not be included in application logs.

Unexpected exception logs preserve traceback locations and
exception types while omitting raw exception messages.

Log files are excluded from version control.

### Viewing Logs

From the project root in Windows PowerShell:

```powershell
Get-Content .\logs\api.log -Tail 40
```

To monitor new log entries:

```powershell
Get-Content .\logs\api.log -Tail 20 -Wait
```

## Error Handling and Security

- Consistent JSON success and error responses.
- Safe messages for unexpected server errors.
- Database rollback after unexpected application exceptions.
- Standard HTTP error header preservation.
- Authorization-header-based JWT authentication.
- SQL parameter hiding in the development configuration.
- Maximum request body size of 1 MB.
- No-store headers for private API responses.

## Backend Verification Evidence

Backend execution screenshots are available in docs/evidence/.

| Evidence | File |
|----------|------|
| Cache hit | 01_cache_hit.png |
| Cache invalidation | 02_cache_invalidation.png |
| Structured API logging | 03_api_logging.png |
| Automated test execution | 04_backend_pytest_results.png |

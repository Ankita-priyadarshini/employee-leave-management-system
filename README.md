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

Project initialization, database models, migrations, account
creation, JWT authentication endpoints, reusable authorization
decorators and automated database and authentication tests
are implemented.

Leave management APIs, record ownership enforcement,
server-side client sessions, user interfaces, caching,
structured logging and additional tests will be implemented
incrementally.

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
| Total | 29 |

All 29 automated tests passed successfully.

Authentication endpoints were also manually verified
using Postman.

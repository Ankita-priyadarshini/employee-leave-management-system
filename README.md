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

Project initialization and environment configuration are in progress. Application implementation, database setup, API documentation, automated tests and execution evidence will be added incrementally.

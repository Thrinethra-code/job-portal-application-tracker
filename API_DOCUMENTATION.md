
# CareerConnect REST API Documentation

CareerConnect is a Flask-based job portal that provides REST APIs for job browsing, candidate authentication, job applications, and administration.

## Base URL

```text
http://127.0.0.1:5000
```

## Authentication

Protected endpoints require a logged-in user.

- Login using `/api/login`.
- The API returns a session cookie.
- Send that cookie with subsequent requests.
- Admin endpoints require an account with `is_admin = True`.

## 1. Get All Jobs

**GET** `/api/jobs`

Returns available jobs.

Example response:

```json
{
  "success": true,
  "count": 1,
  "jobs": [
    {
      "id": 1,
      "title": "Python Developer",
      "company": "Tech Solutions",
      "location": "Hyderabad"
    }
  ]
}
```

## 2. Get Job Details

**GET** `/api/jobs/<id>`

Returns details of a specific job.

Example:

```text
GET /api/jobs/1
```

## 3. Candidate Registration

**POST** `/api/register`

Request body:

```json
{
  "name": "API Test User",
  "email": "apitest@example.com",
  "password": "testpassword123"
}
```

## 4. Candidate Login

**POST** `/api/login`

Request body:

```json
{
  "email": "apitest@example.com",
  "password": "testpassword123"
}
```

Successful login establishes an authenticated session.

## 5. Apply for a Job

**POST** `/api/applications`

Requires candidate authentication.

Request body:

```json
{
  "job_id": 1
}
```

The logged-in candidate is automatically associated with the application.

Duplicate applications are prevented.

## 6. Get My Applications

**GET** `/api/my-applications`

Requires candidate authentication.

Returns the logged-in candidate's applications, including job details and application status.

## 7. Admin - Get All Applications

**GET** `/api/admin/applications`

Requires admin authentication.

Returns all applications with candidate details, job details, and application statuses.

## 8. Admin - Update Application Status

**PATCH** `/api/admin/applications/<application_id>`

Requires admin authentication.

Request body:

```json
{
  "status": "Shortlisted"
}
```

Allowed statuses:

- Applied
- Shortlisted
- Rejected

## HTTP Status Codes

| Code | Meaning |
|---|---|
| 200 | Request successful |
| 201 | Resource created |
| 400 | Invalid request |
| 401 | Authentication required |
| 403 | Access forbidden |
| 404 | Resource not found |
| 409 | Duplicate resource or conflict |

## Security Features

- Password hashing.
- Session-based authentication.
- Admin role-based access control.
- Duplicate application prevention.
- Resume PDF validation.
- Secure resume filenames.
- Server-side input validation.

## Technology Stack

- Python
- Flask
- Flask-SQLAlchemy
- SQLite
- Flask-Login
- HTML
- CSS
- JavaScript
- Pytest

## Running the Project

Activate the virtual environment:

```powershell
.\venv\Scripts\Activate.ps1
```

Set the development secret:

```powershell
$env:SECRET_KEY = "your-development-secret"
```

Start the application:

```powershell
python app.py
```

Run automated tests:

```powershell
python -m pytest -v
```

## Project Repository

https://github.com/Thrinethra-code/job-portal-application-tracker

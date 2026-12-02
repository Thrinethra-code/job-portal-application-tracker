# CareerConnect – Job Portal & Application Tracking System

CareerConnect is a full-stack job portal built using Python and Flask. It allows candidates to explore job opportunities, apply for jobs, upload resumes, and track their application statuses.

The platform also provides an admin dashboard to manage job listings and candidate applications.

**Live Demo:** https://job-portal-application-tracker.onrender.com

**GitHub Repository:** https://github.com/Thrinethra-code/job-portal-application-tracker

## Features

### Authentication & Authorization
- User registration and login
- Secure password hashing
- Session-based authentication
- Role-based access control for candidates and administrators
- CSRF protection
- Login rate limiting

### Job Management
- Browse available job listings
- Search jobs by keyword and location
- View detailed job descriptions
- Pagination
- Admin can add, edit, and delete job listings

### Application Management
- Apply for jobs with PDF resume uploads
- Resume file type and size validation
- Unique resume filenames
- Duplicate application prevention
- Track application statuses

### Admin Dashboard
- View candidate applications
- Manage job listings
- Update application statuses
- Download candidate resumes

### REST API
- Retrieve job listings
- Retrieve individual job details
- Candidate registration and login
- Submit job applications
- View candidate applications
- Admin application management
- JSON responses and appropriate HTTP status codes

### Testing
- Automated testing using Pytest
- Separate test database
- Authentication and authorization tests
- Job browsing and application tests
- Resume validation tests
- REST API tests

**Test results:** 21 tests passing.

## Technologies Used

| Technology | Purpose |
|---|---|
| Python | Backend development |
| Flask | Web framework |
| Flask-SQLAlchemy | ORM and database operations |
| Flask-Login | User authentication |
| Flask-WTF | CSRF protection |
| Flask-Limiter | Login rate limiting |
| SQLite | Local development and testing |
| PostgreSQL | Production database |
| HTML5 | Page structure |
| CSS3 | Styling |
| JavaScript | Frontend interactions |
| Pytest | Automated testing |
| Gunicorn | Production application server |
| Render | Application deployment |
| Git & GitHub | Version control |

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/Thrinethra-code/job-portal-application-tracker.git
cd job-portal-application-tracker
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

### 3. Activate the virtual environment

Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure environment variables

Windows PowerShell:

```powershell
$env:SECRET_KEY = "your-own-long-random-secret-key"
```

For PostgreSQL deployments, configure `DATABASE_URL` with your database connection string.

Use your own secret key and database credentials. Never commit secrets to GitHub.

### 6. Run the application

```bash
python app.py
```

Open your browser:

```text
http://127.0.0.1:5000
```

## Running Automated Tests

Run the test suite:

```bash
python -m pytest -v
```

The project currently has **21 passing automated tests** covering authentication, authorization, job management, applications, and API functionality.

## Security Features

- Password hashing
- Role-based access control
- CSRF protection
- Login rate limiting
- Duplicate application prevention
- Resume file validation
- File size restrictions
- Unique uploaded resume filenames
- Environment-based secret key configuration
- API authentication and authorization

## Deployment

The application is deployed using:

- Render for application hosting
- PostgreSQL for production database storage
- Gunicorn as the production application server

**Live Application:** https://job-portal-application-tracker.onrender.com

## Future Improvements
## Screenshots

### Home Page
![Home Page](screenshots/home.png)

### Job Details
![Job Details](screenshots/job-details.png)

### My Applications
![My Applications](screenshots/my-applications.png)

### Admin Dashboard
![Admin Dashboard](screenshots/admin-dashboard.png)

### Admin Applications
![Admin Applications](screenshots/admin-applications.png)

### Candidate Application Status
![Candidate Application Status](screenshots/candid-application-status.png)

- Email notifications for application status updates
- Enhanced candidate and recruiter features
- Additional analytics for administrators

## Author

**Thrinethra**

GitHub: https://github.com/Thrinethra-code

## License

This project is developed for learning and portfolio purposes.
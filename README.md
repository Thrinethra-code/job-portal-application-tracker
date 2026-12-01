
# CareerConnect – Job Portal & Application Tracking System

CareerConnect is a full-stack web application built using Python and Flask that allows candidates to explore job opportunities, apply for jobs, upload resumes, and track application statuses.

The platform also provides an admin dashboard to manage job listings and monitor candidate applications.

## Features

### Authentication & Authorization
- User registration and login
- Secure password hashing
- Session-based authentication
- Role-based access control for candidates and admins

### Job Management
- Browse available job listings
- Search jobs by keyword and location
- View detailed job descriptions
- Pagination for job listings
- Admin can add, edit, and delete jobs

### Application Management
- Apply for jobs with PDF resume uploads
- Resume file type and size validation
- Unique resume filenames
- Duplicate application prevention
- Track application status
- Application statuses: Applied, Shortlisted, Rejected

### Admin Dashboard
- View candidate applications
- Manage job listings
- Update application statuses
- Download candidate resumes

### Testing
- Automated tests using Pytest
- Separate test database
- Authentication and authorization tests
- Job browsing and application tests
- Resume validation tests

## Technologies Used

| Technology | Purpose |
|---|---|
| Python | Backend development |
| Flask | Web framework |
| Flask-SQLAlchemy | ORM and database operations |
| Flask-Login | User authentication |
| SQLite | Database |
| HTML5 | Page structure |
| CSS3 | Styling |
| JavaScript | Frontend interactions |
| Pytest | Automated testing |
| Git & GitHub | Version control |

## Project Structure

```text
job-portal/
│
├── tests/
│   ├── conftest.py
│   ├── test_auth.py
│   ├── test_jobs.py
│   └── test_applications.py
│
├── templates/
├── static/
│   ├── css/
│   ├── js/
│   └── images/
│
├── database/
├── uploads/
│   └── resumes/
│
├── app.py
├── models.py
├── seed_jobs.py
├── make_admin.py
├── requirements.txt
└── README.md
```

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

### 5. Configure the secret key

Windows PowerShell:

```powershell
$env:SECRET_KEY = "your-own-long-random-secret-key"
```

Use a unique secret key for your environment.

### 6. Run the application

```bash
python app.py
```

Open your browser and visit:

```text
http://127.0.0.1:5000
```

## Running Automated Tests

Run the test suite using:

```bash
python -m pytest -v
```

The project currently includes 12 automated tests covering authentication, job browsing, application management, resume validation, and admin functionality.

## Security Features

- Password hashing
- Role-based access control
- Duplicate application prevention
- Resume file validation
- File size restrictions
- Unique uploaded resume filenames
- Environment-based secret key configuration

## Future Improvements

- CSRF protection
- Login rate limiting
- REST API development
- Email notifications
- Production deployment
- PostgreSQL integration

## Author

**Thrinethra**

GitHub: [Thrinethra-code](https://github.com/Thrinethra-code)

## License

This project is developed for learning and portfolio purposes.

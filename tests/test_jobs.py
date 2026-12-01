
from app import app
from models import db, User, Job
from werkzeug.security import generate_password_hash


def create_user(email, is_admin=False):

    user = User(
        name="Test User",
        email=email,
        password=generate_password_hash("testpassword123"),
        is_admin=is_admin
    )

    db.session.add(user)
    db.session.commit()

    return user


def create_job():

    job = Job(
        title="Python Backend Developer",
        company="Test Company",
        location="Hyderabad",
        salary="4 LPA",
        description="Python Flask backend development."
    )

    db.session.add(job)
    db.session.commit()

    return job


# =================================
# TEST PUBLIC JOB BROWSING
# =================================

def test_public_job_browsing(client):

    with app.app_context():
        create_job()

    response = client.get("/jobs")

    assert response.status_code == 200
    assert b"Python Backend Developer" in response.data


# =================================
# TEST JOB DETAILS
# =================================

def test_job_details(client):

    with app.app_context():
        job = create_job()
        job_id = job.id

    response = client.get(f"/job/{job_id}")

    assert response.status_code == 200
    assert b"Python Backend Developer" in response.data


# =================================
# TEST CANDIDATE CANNOT ACCESS ADMIN
# =================================

def test_candidate_admin_access_denied(client):

    with app.app_context():
        create_user("candidate@example.com")

    client.post(
        "/login",
        data={
            "email": "candidate@example.com",
            "password": "testpassword123"
        }
    )

    response = client.get("/admin")

    assert response.status_code == 302
    assert response.location == "/"


# =================================
# TEST ADMIN ACCESS
# =================================

def test_admin_dashboard_access(client):

    with app.app_context():
        create_user("admin@example.com", is_admin=True)

    client.post(
        "/login",
        data={
            "email": "admin@example.com",
            "password": "testpassword123"
        }
    )

    response = client.get("/admin")

    assert response.status_code == 200

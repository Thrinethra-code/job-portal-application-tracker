
import pytest

from werkzeug.security import generate_password_hash

from models import db, User, Job, Application


# =================================
# TEST DATA HELPERS
# =================================

def create_user(email, is_admin=False):

    user = User(
        name="Test User",
        email=email,
        password=generate_password_hash("testpassword123"),
        is_admin=is_admin
    )

    db.session.add(user)
    db.session.commit()

    return user.id


def create_job():

    job = Job(
        title="Python Developer",
        company="Tech Solutions",
        location="Hyderabad",
        description="Develop backend applications using Python.",
        salary="3-5 LPA"
    )

    db.session.add(job)
    db.session.commit()

    return job.id


def login(client, email):

    return client.post(
        "/api/login",
        json={
            "email": email,
            "password": "testpassword123"
        }
    )


# =================================
# API AUTHENTICATION TESTS
# =================================

def test_api_login_success(client):

    with client.application.app_context():
        create_user("candidate@example.com")

    response = login(client, "candidate@example.com")

    assert response.status_code == 200
    assert response.json["success"] is True


def test_api_login_invalid_credentials(client):

    response = login(client, "unknown@example.com")

    assert response.status_code in [401, 400]


# =================================
# JOB API TESTS
# =================================

def test_api_get_jobs(client):

    with client.application.app_context():
        create_job()

    response = client.get("/api/jobs")

    assert response.status_code == 200
    assert response.json["success"] is True
    assert response.json["count"] == 1


# =================================
# APPLICATION API TESTS
# =================================

def test_api_apply_for_job(client):

    with client.application.app_context():
        create_user("candidate@example.com")
        job_id = create_job()

    login(client, "candidate@example.com")

    response = client.post(
        "/api/applications",
        json={"job_id": job_id}
    )

    assert response.status_code == 201
    assert response.json["success"] is True


def test_api_duplicate_application(client):

    with client.application.app_context():
        user_id = create_user("candidate@example.com")
        job_id = create_job()

        application = Application(
            user_id=user_id,
            job_id=job_id
        )

        db.session.add(application)
        db.session.commit()

    login(client, "candidate@example.com")

    response = client.post(
        "/api/applications",
        json={"job_id": job_id}
    )

    assert response.status_code == 409


def test_api_my_applications(client):

    with client.application.app_context():
        user_id = create_user("candidate@example.com")
        job_id = create_job()

        application = Application(
            user_id=user_id,
            job_id=job_id
        )

        db.session.add(application)
        db.session.commit()

    login(client, "candidate@example.com")

    response = client.get("/api/my-applications")

    assert response.status_code == 200
    assert response.json["count"] == 1


# =================================
# ADMIN API TESTS
# =================================

def test_api_admin_get_applications(client):

    with client.application.app_context():
        admin_id = create_user(
            "admin@example.com",
            is_admin=True
        )

        candidate_id = create_user("candidate@example.com")
        job_id = create_job()

        application = Application(
            user_id=candidate_id,
            job_id=job_id
        )

        db.session.add(application)
        db.session.commit()

    login(client, "admin@example.com")

    response = client.get("/api/admin/applications")

    assert response.status_code == 200
    assert response.json["count"] == 1


def test_candidate_cannot_access_admin_api(client):

    with client.application.app_context():
        create_user("candidate@example.com")

    login(client, "candidate@example.com")

    response = client.get("/api/admin/applications")

    assert response.status_code == 403


def test_admin_update_application_status(client):

    with client.application.app_context():
        create_user("admin@example.com", is_admin=True)
        candidate_id = create_user("candidate@example.com")
        job_id = create_job()

        application = Application(
            user_id=candidate_id,
            job_id=job_id
        )

        db.session.add(application)
        db.session.commit()

        application_id = application.id

    login(client, "admin@example.com")

    response = client.patch(
        f"/api/admin/applications/{application_id}",
        json={"status": "Shortlisted"}
    )

    assert response.status_code == 200
    assert response.json["application"]["status"] == "Shortlisted"


import io
import app as app_module

from app import app
from models import db, User, Job, Application
from werkzeug.security import generate_password_hash


# =================================
# HELPER FUNCTIONS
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


def login_candidate(client, email="candidate@example.com"):

    client.post(
        "/login",
        data={
            "email": email,
            "password": "testpassword123"
        }
    )


# =================================
# TEST SUCCESSFUL JOB APPLICATION
# =================================

def test_successful_job_application(client, tmp_path, monkeypatch):

    monkeypatch.setattr(
        app_module,
        "UPLOAD_FOLDER",
        tmp_path
    )

    with app.app_context():

        user = create_user("candidate@example.com")
        job = create_job()

        user_id = user.id
        job_id = job.id

    login_candidate(client)

    response = client.post(
        f"/apply/{job_id}",
        data={
            "resume": (
                io.BytesIO(b"%PDF-1.4\nTest resume content"),
                "resume.pdf"
            )
        },
        content_type="multipart/form-data"
    )

    assert response.status_code == 302
    assert response.location == f"/job/{job_id}"

    with app.app_context():

        application = Application.query.filter_by(
            user_id=user_id,
            job_id=job_id
        ).first()

        assert application is not None
        assert application.resume_filename is not None

        assert (
            tmp_path / application.resume_filename
        ).exists()


# =================================
# TEST DUPLICATE APPLICATION
# =================================

def test_duplicate_application_prevention(client):

    with app.app_context():

        user = create_user("duplicate@example.com")
        job = create_job()

        job_id = job.id

        existing_application = Application(
            user_id=user.id,
            job_id=job_id
        )

        db.session.add(existing_application)
        db.session.commit()

        user_id = user.id

    login_candidate(client, "duplicate@example.com")

    response = client.post(
        f"/apply/{job_id}"
    )

    assert response.status_code == 302
    assert response.location == f"/job/{job_id}"

    with app.app_context():

        application_count = Application.query.filter_by(
            user_id=user_id,
            job_id=job_id
        ).count()

        assert application_count == 1


# =================================
# TEST INVALID RESUME EXTENSION
# =================================

def test_invalid_resume_extension(client):

    with app.app_context():

        create_user("invalidfile@example.com")
        job = create_job()
        job_id = job.id

    login_candidate(client, "invalidfile@example.com")

    response = client.post(
        f"/apply/{job_id}",
        data={
            "resume": (
                io.BytesIO(b"%PDF-1.4\nTest content"),
                "resume.txt"
            )
        },
        content_type="multipart/form-data"
    )

    assert response.status_code == 302

    with app.app_context():

        assert Application.query.filter_by(
            job_id=job_id
        ).count() == 0


# =================================
# TEST INVALID PDF SIGNATURE
# =================================

def test_invalid_pdf_signature(client):

    with app.app_context():

        create_user("invalidpdf@example.com")
        job = create_job()
        job_id = job.id

    login_candidate(client, "invalidpdf@example.com")

    response = client.post(
        f"/apply/{job_id}",
        data={
            "resume": (
                io.BytesIO(b"This is not a PDF"),
                "resume.pdf"
            )
        },
        content_type="multipart/form-data"
    )

    assert response.status_code == 302

    with app.app_context():

        assert Application.query.filter_by(
            job_id=job_id
        ).count() == 0


# =================================
# TEST ADMIN APPLICATION STATUS UPDATE
# =================================

def test_admin_update_application_status(client):

    with app.app_context():

        user = create_user("applicant@example.com")

        create_user(
            "admin@example.com",
            is_admin=True
        )

        job = create_job()

        application = Application(
            user_id=user.id,
            job_id=job.id
        )

        db.session.add(application)
        db.session.commit()

        application_id = application.id

    client.post(
        "/login",
        data={
            "email": "admin@example.com",
            "password": "testpassword123"
        }
    )

    response = client.post(
        f"/admin/application/{application_id}/update",
        data={
            "status": "Shortlisted"
        }
    )

    assert response.status_code == 302
    assert response.location == "/admin"

    with app.app_context():

        updated_application = db.session.get(
            Application,
            application_id
        )

        assert updated_application.status == "Shortlisted"

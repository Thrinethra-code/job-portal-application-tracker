
import pytest

from app import app, limiter
from models import db, User


@pytest.fixture
def client():

    app.config.update(
        TESTING=True,
        WTF_CSRF_ENABLED=False,
        RATELIMIT_ENABLED=False
    )

    limiter.enabled = False

    # Create a clean test database before each test

    with app.app_context():

        db.drop_all()

        db.create_all()

    with app.test_client() as client:

        yield client

    with app.app_context():

        db.session.remove()
        db.drop_all()


# =================================
# TEST USER REGISTRATION
# =================================

def test_user_registration(client):

    response = client.post(
        "/register",
        data={
            "name": "Test User",
            "email": "test@example.com",
            "password": "testpassword123"
        }
    )

    assert response.status_code == 302

    with app.app_context():

        user = User.query.filter_by(
            email="test@example.com"
        ).first()

        assert user is not None
        assert user.name == "Test User"


# =================================
# TEST USER LOGIN
# =================================

def test_user_login(client):

    # First register a user

    client.post(
        "/register",
        data={
            "name": "Test User",
            "email": "login@example.com",
            "password": "testpassword123"
        }
    )

    # Log out the newly registered user

    client.get("/logout")

    # Now test login

    response = client.post(
        "/login",
        data={
            "email": "login@example.com",
            "password": "testpassword123"
        }
    )

    assert response.status_code == 302
    assert response.location == "/"


# =================================
# TEST INVALID LOGIN
# =================================

def test_invalid_login(client):

    response = client.post(
        "/login",
        data={
            "email": "wrong@example.com",
            "password": "wrongpassword"
        }
    )

    assert response.status_code == 200

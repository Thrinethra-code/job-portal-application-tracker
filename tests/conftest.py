
import os
import tempfile
import pytest

# =================================
# TEST DATABASE CONFIGURATION
# =================================

TEST_DB = os.path.join(
    tempfile.gettempdir(),
    "careerconnect_pytest.db"
)

os.environ["SECRET_KEY"] = "pytest-test-secret-key"

os.environ["DATABASE_URL"] = (
    "sqlite:///" + TEST_DB.replace("\\", "/")
)


# =================================
# IMPORT APPLICATION
# =================================

from app import app, limiter
from models import db


# =================================
# PYTEST CLIENT FIXTURE
# =================================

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

        db.drop_all()

        db.create_all()

    # Create Flask test client

    with app.test_client() as test_client:

        yield test_client

    # Clean up after each test

    with app.app_context():

        db.session.remove()

        db.drop_all()

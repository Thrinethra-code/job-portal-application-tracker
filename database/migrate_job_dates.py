import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from sqlalchemy import inspect, text

from app import app
from models import db

with app.app_context():
    columns = [
        column["name"]
        for column in inspect(db.engine).get_columns("job")
    ]

    if "created_at" not in columns:
        db.session.execute(
            text("ALTER TABLE job ADD COLUMN created_at DATETIME")
        )

    db.session.execute(
        text("""
            UPDATE job
            SET created_at = CURRENT_TIMESTAMP
            WHERE created_at IS NULL
        """)
    )

    db.session.commit()

    print("Job posting dates migration completed!")

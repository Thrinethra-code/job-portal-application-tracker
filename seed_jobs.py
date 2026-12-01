
from app import app
from models import db, Job

with app.app_context():

    if Job.query.count() == 0:

        sample_jobs = [
            Job(
                title="Python Developer",
                company="Tech Solutions",
                location="Hyderabad",
                description="Develop backend applications using Python and Flask.",
                salary="3-5 LPA"
            ),
            Job(
                title="Junior Web Developer",
                company="Digital Works",
                location="Bangalore",
                description="Build responsive websites using HTML, CSS and JavaScript.",
                salary="2.5-4 LPA"
            ),
            Job(
                title="Backend Developer",
                company="Code Technologies",
                location="Remote",
                description="Develop APIs and backend services using Python.",
                salary="4-6 LPA"
            )
        ]

        db.session.add_all(sample_jobs)
        db.session.commit()

        print("Sample jobs added successfully!")

    else:
        print("Jobs already exist. No new jobs added.")

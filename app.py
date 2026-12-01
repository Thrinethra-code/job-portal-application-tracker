
from pathlib import Path

from flask import Flask, render_template, request, redirect, url_for, flash
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import (
    LoginManager,
    login_user,
    logout_user,
    login_required,
    current_user
)

from models import db, User, Application, Job


# ---------------------------------
# APPLICATION CONFIGURATION
# ---------------------------------

app = Flask(__name__)

app.config["SECRET_KEY"] = "careerconnect-development-key"

db_path = Path(app.root_path) / "database" / "job_portal.db"

app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{db_path.as_posix()}"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db.init_app(app)


# ---------------------------------
# LOGIN CONFIGURATION
# ---------------------------------

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


# ---------------------------------
# HOME PAGE
# ---------------------------------

@app.route("/")
def home():
    return render_template("index.html")


# ---------------------------------
# USER REGISTRATION
# ---------------------------------

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]

        existing_user = User.query.filter_by(email=email).first()

        if existing_user:
            flash("Email already registered. Please login.")
            return redirect(url_for("register"))

        hashed_password = generate_password_hash(password)

        new_user = User(
            name=name,
            email=email,
            password=hashed_password
        )

        db.session.add(new_user)
        db.session.commit()

        login_user(new_user)

        return redirect(url_for("home"))

    return render_template("register.html")


# ---------------------------------
# USER LOGIN
# ---------------------------------

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form["email"]
        password = request.form["password"]

        user = User.query.filter_by(email=email).first()

        if user and check_password_hash(user.password, password):
            login_user(user)
            return redirect(url_for("home"))

        flash("Invalid email or password.")

    return render_template("login.html")


# ---------------------------------
# USER LOGOUT
# ---------------------------------

@app.route("/logout")
@login_required
def logout():

    logout_user()

    return redirect(url_for("home"))


# ---------------------------------
# USER DASHBOARD
# ---------------------------------

@app.route("/dashboard")
@login_required
def dashboard():

    applications = Application.query.filter_by(
        user_id=current_user.id
    ).all()

    total_applications = len(applications)

    shortlisted = sum(
        1 for application in applications
        if application.status == "Shortlisted"
    )

    rejected = sum(
        1 for application in applications
        if application.status == "Rejected"
    )

    return render_template(
        "dashboard.html",
        applications=applications,
        total_applications=total_applications,
        shortlisted=shortlisted,
        rejected=rejected
    )


# ---------------------------------
# ADMIN DASHBOARD
# ---------------------------------

@app.route("/admin")
@login_required
def admin_dashboard():

    if not current_user.is_admin:
        flash("Access denied. Admin privileges required.")
        return redirect(url_for("home"))

    applications = Application.query.all()

    return render_template(
        "admin.html",
        applications=applications
    )


# ---------------------------------
# ADD NEW JOB (ADMIN ONLY)
# ---------------------------------

@app.route("/admin/add-job", methods=["GET", "POST"])
@login_required
def add_job():

    if not current_user.is_admin:
        flash("Access denied.")
        return redirect(url_for("home"))

    if request.method == "POST":

        title = request.form["title"]
        company = request.form["company"]
        location = request.form["location"]
        salary = request.form["salary"]
        description = request.form["description"]

        new_job = Job(
            title=title,
            company=company,
            location=location,
            salary=salary,
            description=description
        )

        db.session.add(new_job)
        db.session.commit()

        flash("Job published successfully!")

        return redirect(url_for("admin_dashboard"))

    return render_template("add_job.html")


# ---------------------------------
# UPDATE APPLICATION STATUS (ADMIN ONLY)
# ---------------------------------

@app.route(
    "/admin/application/<int:application_id>/update",
    methods=["POST"],
    endpoint="update_application"
)
@login_required
def update_application(application_id):

    if not current_user.is_admin:
        flash("Access denied.")
        return redirect(url_for("home"))

    application = Application.query.get_or_404(application_id)

    new_status = request.form.get("status")

    allowed_statuses = ["Applied", "Shortlisted", "Rejected"]

    if new_status not in allowed_statuses:
        flash("Invalid application status.")
        return redirect(url_for("admin_dashboard"))

    application.status = new_status

    db.session.commit()

    flash("Application status updated successfully!")

    return redirect(url_for("admin_dashboard"))


# ---------------------------------
# BROWSE AND SEARCH JOBS
# ---------------------------------

@app.route("/jobs")
@login_required
def jobs():

    keyword = request.args.get("keyword", "")
    location = request.args.get("location", "")

    query = Job.query

    if keyword:
        query = query.filter(
            Job.title.ilike(f"%{keyword}%")
        )

    if location:
        query = query.filter(
            Job.location.ilike(f"%{location}%")
        )

    all_jobs = query.all()

    return render_template(
        "jobs.html",
        jobs=all_jobs
    )


# ---------------------------------
# JOB DETAILS
# ---------------------------------

@app.route("/job/<int:job_id>")
@login_required
def job_details(job_id):

    job = Job.query.get_or_404(job_id)

    return render_template(
        "job_details.html",
        job=job
    )


# ---------------------------------
# APPLY FOR A JOB
# ---------------------------------

@app.route("/apply/<int:job_id>", methods=["POST"])
@login_required
def apply_job(job_id):

    job = Job.query.get_or_404(job_id)

    existing_application = Application.query.filter_by(
        user_id=current_user.id,
        job_id=job.id
    ).first()

    if existing_application:
        flash("You have already applied for this job.")
        return redirect(url_for("job_details", job_id=job.id))

    new_application = Application(
        user_id=current_user.id,
        job_id=job.id
    )

    db.session.add(new_application)
    db.session.commit()

    flash("Application submitted successfully!")

    return redirect(url_for("dashboard"))


# ---------------------------------
# CREATE DATABASE TABLES
# ---------------------------------

with app.app_context():
    db.create_all()


# ---------------------------------
# RUN APPLICATION
# ---------------------------------

if __name__ == "__main__":
    app.run(debug=True)

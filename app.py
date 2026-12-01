
import os

from pathlib import Path
from uuid import uuid4

from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    send_from_directory
)

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from werkzeug.utils import secure_filename

from sqlalchemy.exc import IntegrityError

from flask_login import (
    LoginManager,
    login_user,
    logout_user,
    login_required,
    current_user
)

from models import db, User, Application, Job


# =================================
# APPLICATION CONFIGURATION
# =================================

app = Flask(__name__)

secret_key = os.environ.get("SECRET_KEY")

if not secret_key:
    raise RuntimeError(
        "SECRET_KEY environment variable is missing. "
        "Set SECRET_KEY before running the application."
    )

app.config["SECRET_KEY"] = secret_key

db_path = Path(app.root_path) / "database" / "job_portal.db"

app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get(
    "DATABASE_URL",
    f"sqlite:///{db_path.as_posix()}"
)

app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False


# =================================
# RESUME UPLOAD CONFIGURATION
# =================================

UPLOAD_FOLDER = Path(app.root_path) / "uploads" / "resumes"

UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)

app.config["UPLOAD_FOLDER"] = str(UPLOAD_FOLDER)

app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024

ALLOWED_EXTENSIONS = {"pdf"}

db.init_app(app)


# =================================
# FILE VALIDATION
# =================================

def allowed_file(filename):

    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
    )


@app.errorhandler(413)
def file_too_large(error):

    return "Resume file is too large. Maximum allowed size is 5 MB.", 413


# =================================
# LOGIN CONFIGURATION
# =================================

login_manager = LoginManager()

login_manager.init_app(app)

login_manager.login_view = "login"


@login_manager.user_loader
def load_user(user_id):

    return db.session.get(User, int(user_id))


# =================================
# HOME PAGE
# =================================

@app.route("/")
def home():

    return render_template("index.html")


# =================================
# USER REGISTRATION
# =================================

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form.get("name", "").strip()

        email = request.form.get("email", "").strip().lower()

        password = request.form.get("password", "")

        if not name or not email or not password:

            flash("Please fill in all required fields.")

            return redirect(url_for("register"))

        existing_user = User.query.filter_by(email=email).first()

        if existing_user:

            flash("Email already registered. Please login.")

            return redirect(url_for("register"))

        new_user = User(
            name=name,
            email=email,
            password=generate_password_hash(password)
        )

        db.session.add(new_user)

        db.session.commit()

        login_user(new_user)

        return redirect(url_for("home"))

    return render_template("register.html")


# =================================
# USER LOGIN
# =================================

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()

        password = request.form.get("password", "")

        user = User.query.filter_by(email=email).first()

        if user and check_password_hash(user.password, password):

            login_user(user)

            return redirect(url_for("home"))

        flash("Invalid email or password.")

    return render_template("login.html")


# =================================
# USER LOGOUT
# =================================

@app.route("/logout")
@login_required
def logout():

    logout_user()

    return redirect(url_for("home"))


# =================================
# CANDIDATE DASHBOARD
# =================================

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


# =================================
# ADMIN DASHBOARD
# =================================

@app.route("/admin")
@login_required
def admin_dashboard():

    if not current_user.is_admin:

        flash("Access denied. Admin privileges required.")

        return redirect(url_for("home"))

    applications = Application.query.order_by(
        Application.applied_at.desc()
    ).all()

    jobs = Job.query.order_by(Job.id.desc()).all()

    return render_template(
        "admin.html",
        applications=applications,
        jobs=jobs
    )


# =================================
# ADD NEW JOB (ADMIN ONLY)
# =================================

@app.route("/admin/add-job", methods=["GET", "POST"])
@login_required
def add_job():

    if not current_user.is_admin:

        flash("Access denied.")

        return redirect(url_for("home"))

    if request.method == "POST":

        title = request.form.get("title", "").strip()

        company = request.form.get("company", "").strip()

        location = request.form.get("location", "").strip()

        salary = request.form.get("salary", "").strip()

        description = request.form.get("description", "").strip()

        if not title or not company or not location or not description:

            flash("Please fill in all required fields.")

            return render_template("add_job.html")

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


# =================================
# EDIT EXISTING JOB (ADMIN ONLY)
# =================================

@app.route("/admin/job/<int:job_id>/edit", methods=["GET", "POST"])
@login_required
def edit_job(job_id):

    if not current_user.is_admin:

        flash("Access denied.")

        return redirect(url_for("home"))

    job = db.get_or_404(Job, job_id)

    if request.method == "POST":

        title = request.form.get("title", "").strip()

        company = request.form.get("company", "").strip()

        location = request.form.get("location", "").strip()

        salary = request.form.get("salary", "").strip()

        description = request.form.get("description", "").strip()

        if not title or not company or not location or not description:

            flash("Please fill in all required fields.")

            return render_template("edit_job.html", job=job)

        job.title = title

        job.company = company

        job.location = location

        job.salary = salary

        job.description = description

        db.session.commit()

        flash("Job updated successfully!")

        return redirect(url_for("admin_dashboard"))

    return render_template("edit_job.html", job=job)


# =================================
# DELETE JOB (ADMIN ONLY)
# =================================

@app.route("/admin/job/<int:job_id>/delete", methods=["POST"])
@login_required
def delete_job(job_id):

    if not current_user.is_admin:

        flash("Access denied.")

        return redirect(url_for("home"))

    job = db.get_or_404(Job, job_id)

    if job.applications:

        flash(
            "This job cannot be deleted because candidates have applied."
        )

        return redirect(url_for("admin_dashboard"))

    db.session.delete(job)

    db.session.commit()

    flash("Job deleted successfully!")

    return redirect(url_for("admin_dashboard"))


# =================================
# UPDATE APPLICATION STATUS
# =================================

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

    application = db.get_or_404(Application, application_id)

    new_status = request.form.get("status")

    allowed_statuses = [
        "Applied",
        "Shortlisted",
        "Rejected"
    ]

    if new_status not in allowed_statuses:

        flash("Invalid application status.")

        return redirect(url_for("admin_dashboard"))

    application.status = new_status

    db.session.commit()

    flash("Application status updated successfully!")

    return redirect(url_for("admin_dashboard"))


# =================================
# BROWSE AND SEARCH JOBS (PUBLIC)
# WITH PAGINATION
# =================================

@app.route("/jobs")
def jobs():

    keyword = request.args.get("keyword", "").strip()

    location = request.args.get("location", "").strip()

    page = request.args.get("page", 1, type=int)

    page = max(page, 1)

    query = Job.query

    if keyword:

        search_term = f"%{keyword}%"

        query = query.filter(
            (Job.title.ilike(search_term)) |
            (Job.company.ilike(search_term)) |
            (Job.description.ilike(search_term))
        )

    if location:

        query = query.filter(
            Job.location.ilike(f"%{location}%")
        )

    pagination = query.order_by(
        Job.id.desc()
    ).paginate(
        page=page,
        per_page=5,
        error_out=False
    )

    return render_template(
        "jobs.html",
        jobs=pagination.items,
        pagination=pagination
    )


# =================================
# JOB DETAILS (PUBLIC)
# =================================

@app.route("/job/<int:job_id>")
def job_details(job_id):

    job = db.get_or_404(Job, job_id)

    # Check whether the logged-in candidate has applied

    has_applied = False

    if current_user.is_authenticated and not current_user.is_admin:

        has_applied = Application.query.filter_by(
            user_id=current_user.id,
            job_id=job.id
        ).first() is not None

    return render_template(
        "job_details.html",
        job=job,
        has_applied=has_applied
    )


# =================================
# APPLY FOR JOB WITH RESUME
# PREVENT DUPLICATE APPLICATIONS
# =================================

@app.route("/apply/<int:job_id>", methods=["POST"])
@login_required
def apply_job(job_id):

    job = db.get_or_404(Job, job_id)

    # STEP 1: Check whether the candidate already applied

    existing_application = Application.query.filter_by(
        user_id=current_user.id,
        job_id=job.id
    ).first()

    if existing_application:

        flash("You have already applied for this job.", "info")

        return redirect(url_for("job_details", job_id=job.id))

    # STEP 2: Get uploaded resume

    resume_file = request.files.get("resume")

    if not resume_file or not resume_file.filename:

        flash("Please upload your resume in PDF format.", "error")

        return redirect(url_for("job_details", job_id=job.id))

    # STEP 3: Validate file extension

    if not allowed_file(resume_file.filename):

        flash("Only PDF resume files are allowed.", "error")

        return redirect(url_for("job_details", job_id=job.id))

    # STEP 4: Validate PDF file signature

    if resume_file.read(5) != b"%PDF-":

        flash("Invalid PDF file. Please upload a valid PDF.", "error")

        return redirect(url_for("job_details", job_id=job.id))

    resume_file.seek(0)

    # STEP 5: Secure uploaded filename

    original_filename = secure_filename(resume_file.filename)

    if not original_filename:

        flash("Invalid resume filename.", "error")

        return redirect(url_for("job_details", job_id=job.id))

    # STEP 6: Generate unique filename

    stored_filename = f"{uuid4().hex}_{original_filename[:100]}"

    resume_path = UPLOAD_FOLDER / stored_filename

    # STEP 7: Save resume

    resume_file.save(resume_path)

    try:

        # STEP 8: Create new application

        new_application = Application(
            user_id=current_user.id,
            job_id=job.id,
            resume_filename=stored_filename
        )

        db.session.add(new_application)

        db.session.commit()

    except IntegrityError:

        db.session.rollback()

        if resume_path.exists():

            resume_path.unlink()

        flash("You have already applied for this job.", "info")

        return redirect(url_for("job_details", job_id=job.id))

    except Exception:

        db.session.rollback()

        if resume_path.exists():

            resume_path.unlink()

        raise

    # STEP 9: Success message

    flash(
        "You have successfully applied for this job!",
        "success"
    )

    # IMPORTANT: Return to the SAME job details page

    return redirect(url_for("job_details", job_id=job.id))


# =================================
# ADMIN RESUME DOWNLOAD
# =================================

@app.route("/admin/resume/<int:application_id>")
@login_required
def download_resume(application_id):

    if not current_user.is_admin:

        flash("Access denied.")

        return redirect(url_for("home"))

    application = db.get_or_404(Application, application_id)

    if not application.resume_filename:

        flash("No resume uploaded for this application.")

        return redirect(url_for("admin_dashboard"))

    return send_from_directory(
        app.config["UPLOAD_FOLDER"],
        application.resume_filename,
        as_attachment=True
    )


# =================================
# CREATE DATABASE TABLES
# =================================

with app.app_context():

    db.create_all()


# =================================
# RUN APPLICATION
# =================================

if __name__ == "__main__":

    app.run(debug=True)

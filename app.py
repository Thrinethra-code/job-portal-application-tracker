
import os

from pathlib import Path
from uuid import uuid4

from flask_wtf.csrf import CSRFProtect
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    send_from_directory,
    jsonify
)

from werkzeug.security import generate_password_hash, check_password_hash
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

app.config["WTF_CSRF_ENABLED"] = not app.config.get("TESTING", False)
app.config["WTF_CSRF_TIME_LIMIT"] = 3600

csrf = CSRFProtect(app)
limiter = Limiter(
    get_remote_address,
    app=app,
    default_limits=[],
    storage_uri=os.environ.get(
        "RATELIMIT_STORAGE_URI",
        "memory://"
    )
)

# =================================
# DATABASE CONFIGURATION
# =================================

database_url = os.environ.get("DATABASE_URL")

if database_url:

    if database_url.startswith("postgres://"):
        database_url = database_url.replace(
            "postgres://",
            "postgresql+psycopg2://",
            1
        )

    elif database_url.startswith("postgresql://"):
        database_url = database_url.replace(
            "postgresql://",
            "postgresql+psycopg2://",
            1
        )

else:

    database_url = (
        f"sqlite:///{(Path(app.root_path) / 'database' / 'job_portal.db').as_posix()}"
    )

app.config["SQLALCHEMY_DATABASE_URI"] = database_url
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
    "pool_pre_ping": True
}


# =================================
# SESSION SECURITY
# =================================

is_production = os.environ.get(
    "APP_ENV", "development"
).lower() == "production"

app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SECURE"] = is_production
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

app.config["REMEMBER_COOKIE_HTTPONLY"] = True
app.config["REMEMBER_COOKIE_SECURE"] = is_production
app.config["REMEMBER_COOKIE_SAMESITE"] = "Lax"


# =================================
# DATABASE DIRECTORY
# =================================

(Path(app.root_path) / "database").mkdir(
    parents=True,
    exist_ok=True
)


# =================================
# RESUME UPLOAD CONFIGURATION
# =================================

UPLOAD_FOLDER = Path(app.root_path) / "uploads" / "resumes"

UPLOAD_FOLDER.mkdir(
    parents=True,
    exist_ok=True
)

app.config["UPLOAD_FOLDER"] = str(UPLOAD_FOLDER)
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024

ALLOWED_EXTENSIONS = {"pdf"}


# =================================
# CLOUDINARY CONFIGURATION
# =================================

CLOUDINARY_CLOUD_NAME = os.environ.get(
    "CLOUDINARY_CLOUD_NAME"
)

CLOUDINARY_API_KEY = os.environ.get(
    "CLOUDINARY_API_KEY"
)

CLOUDINARY_API_SECRET = os.environ.get(
    "CLOUDINARY_API_SECRET"
)

CLOUDINARY_URL = os.environ.get(
    "CLOUDINARY_URL"
)

CLOUDINARY_ENABLED = bool(
    CLOUDINARY_URL
    or (
        CLOUDINARY_CLOUD_NAME
        and CLOUDINARY_API_KEY
        and CLOUDINARY_API_SECRET
    )
)


def cloudinary_storage_enabled():

    # Automated tests use local storage to avoid external uploads.
    if app.config.get("TESTING", False):
        return False

    return CLOUDINARY_ENABLED


def get_cloudinary():

    if not CLOUDINARY_ENABLED:
        raise RuntimeError(
            "Cloudinary credentials are not configured."
        )

    try:

        import cloudinary
        import cloudinary.uploader

        if (
            CLOUDINARY_CLOUD_NAME
            and CLOUDINARY_API_KEY
            and CLOUDINARY_API_SECRET
        ):

            cloudinary.config(
                cloud_name=CLOUDINARY_CLOUD_NAME,
                api_key=CLOUDINARY_API_KEY,
                api_secret=CLOUDINARY_API_SECRET,
                secure=True
            )

        elif CLOUDINARY_URL:

            cloudinary.config(
                cloudinary_url=CLOUDINARY_URL,
                secure=True
            )

        return cloudinary, cloudinary.uploader

    except ImportError as error:

        raise RuntimeError(
            "Cloudinary package is missing. "
            "Install it using pip install cloudinary."
        ) from error


def store_resume(resume_file, stored_filename):

    if cloudinary_storage_enabled():

        cloudinary, uploader = get_cloudinary()

        result = uploader.upload(
            resume_file,
            resource_type="raw",
            folder="careerconnect/resumes",
            public_id=stored_filename,
            unique_filename=False,
            overwrite=False
        )

        return result["public_id"], True

    else:

        resume_path = UPLOAD_FOLDER / stored_filename

        resume_file.save(resume_path)

        return stored_filename, False


def delete_stored_resume(stored_filename, cloudinary_storage):

    if not stored_filename:
        return

    try:

        if cloudinary_storage:

            cloudinary, uploader = get_cloudinary()

            uploader.destroy(
                stored_filename,
                resource_type="raw",
                invalidate=True
            )

        else:

            resume_path = UPLOAD_FOLDER / stored_filename

            if resume_path.exists():
                resume_path.unlink()

    except Exception as error:

        app.logger.warning(
            "Resume cleanup failed: %s",
            error
        )


db.init_app(app)


# =================================
# FILE VALIDATION
# =================================

def allowed_file(filename):

    return (
        bool(filename)
        and "." in filename
        and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
    )


@app.errorhandler(413)
def file_too_large(error):

    message = "Resume file is too large. Maximum allowed size is 5 MB."

    if request.path.startswith("/api/"):

        return jsonify({
            "success": False,
            "message": message
        }), 413

    return message, 413


# =================================
# LOGIN CONFIGURATION
# =================================

login_manager = LoginManager()

login_manager.init_app(app)

login_manager.login_view = "login"


@login_manager.unauthorized_handler
def unauthorized():
    if request.path.startswith("/api/"):
        return jsonify({
            "success": False,
            "message": "Authentication required"
        }), 401

    return redirect(url_for("login"))


@login_manager.user_loader
def load_user(user_id):

    try:
        return db.session.get(User, int(user_id))

    except (ValueError, TypeError):
        return None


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

        if len(password) < 8:

            flash("Password must be at least 8 characters.")

            return redirect(url_for("register"))

        existing_user = User.query.filter_by(
            email=email
        ).first()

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
@limiter.limit("5 per minute")
def login():

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = User.query.filter_by(
            email=email
        ).first()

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

    jobs = Job.query.order_by(
        Job.id.desc()
    ).all()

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

            return render_template(
                "edit_job.html",
                job=job
            )

        job.title = title
        job.company = company
        job.location = location
        job.salary = salary
        job.description = description

        db.session.commit()

        flash("Job updated successfully!")

        return redirect(url_for("admin_dashboard"))

    return render_template(
        "edit_job.html",
        job=job
    )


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

    application = db.get_or_404(
        Application,
        application_id
    )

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
# BROWSE AND SEARCH JOBS
# WITH PAGINATION
# =================================

@app.route("/jobs")
def jobs():

    keyword = request.args.get(
        "keyword", ""
    ).strip()

    location = request.args.get(
        "location", ""
    ).strip()

    page = request.args.get(
        "page", 1, type=int
    )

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
# JOB DETAILS
# =================================

@app.route("/job/<int:job_id>")
def job_details(job_id):

    job = db.get_or_404(Job, job_id)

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
# PERSISTENT STORAGE
# =================================

@app.route("/apply/<int:job_id>", methods=["POST"])
@login_required
def apply_job(job_id):

    if current_user.is_admin:

        flash(
            "Admin accounts cannot apply for jobs.",
            "error"
        )

        return redirect(
            url_for("job_details", job_id=job_id)
        )

    job = db.get_or_404(Job, job_id)

    existing_application = Application.query.filter_by(
        user_id=current_user.id,
        job_id=job.id
    ).first()

    if existing_application:

        flash(
            "You have already applied for this job.",
            "info"
        )

        return redirect(
            url_for("job_details", job_id=job.id)
        )

    resume_file = request.files.get("resume")

    if not resume_file or not resume_file.filename:

        flash(
            "Please upload your resume in PDF format.",
            "error"
        )

        return redirect(
            url_for("job_details", job_id=job.id)
        )

    if not allowed_file(resume_file.filename):

        flash(
            "Only PDF resume files are allowed.",
            "error"
        )

        return redirect(
            url_for("job_details", job_id=job.id)
        )

    if resume_file.read(5) != b"%PDF-":

        flash(
            "Invalid PDF file. Please upload a valid PDF.",
            "error"
        )

        return redirect(
            url_for("job_details", job_id=job.id)
        )

    resume_file.seek(0)

    original_filename = secure_filename(
        resume_file.filename
    )

    if not original_filename:

        flash(
            "Invalid resume filename.",
            "error"
        )

        return redirect(
            url_for("job_details", job_id=job.id)
        )

    stored_filename = (
        f"{uuid4().hex}_{original_filename[:100]}"
    )

    stored_resume = None
    cloudinary_storage = False

    try:

        stored_resume, cloudinary_storage = store_resume(
            resume_file,
            stored_filename
        )

        new_application = Application(
            user_id=current_user.id,
            job_id=job.id,
            resume_filename=stored_resume
        )

        db.session.add(new_application)

        db.session.commit()

    except IntegrityError:

        db.session.rollback()

        if stored_resume:

            delete_stored_resume(
                stored_resume,
                cloudinary_storage
            )

        flash(
            "You have already applied for this job.",
            "info"
        )

        return redirect(
            url_for("job_details", job_id=job.id)
        )

    except Exception:

        db.session.rollback()

        if stored_resume:

            delete_stored_resume(
                stored_resume,
                cloudinary_storage
            )

        app.logger.exception(
            "Resume upload or application submission failed."
        )

        flash(
            "Unable to submit your application. Please try again.",
            "error"
        )

        return redirect(
            url_for("job_details", job_id=job.id)
        )

    flash(
        "You have successfully applied for this job!",
        "success"
    )

    return redirect(
        url_for("job_details", job_id=job.id)
    )


# =================================
# ADMIN RESUME DOWNLOAD
# =================================

@app.route("/admin/resume/<int:application_id>")
@login_required
def download_resume(application_id):

    if not current_user.is_admin:

        flash("Access denied.")

        return redirect(url_for("home"))

    application = db.get_or_404(
        Application,
        application_id
    )

    if not application.resume_filename:

        flash(
            "No resume uploaded for this application."
        )

        return redirect(
            url_for("admin_dashboard")
        )

    stored_filename = application.resume_filename

    # Persistent Cloudinary resume download
    if cloudinary_storage_enabled():

        try:

            cloudinary, uploader = get_cloudinary()

            from cloudinary.utils import cloudinary_url

            download_url, options = cloudinary_url(
                stored_filename,
                resource_type="raw",
                secure=True,
                flags="attachment"
            )

            return redirect(download_url)

        except Exception:

            app.logger.exception(
                "Cloudinary resume download failed."
            )

            flash(
                "Unable to download the resume right now."
            )

            return redirect(
                url_for("admin_dashboard")
            )

    # Local development and automated testing
    return send_from_directory(
        app.config["UPLOAD_FOLDER"],
        stored_filename,
        as_attachment=True
    )


# =================================
# CREATE DATABASE TABLES
# =================================

with app.app_context():

    db.create_all()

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


# =================================
# REST API - GET ALL JOBS
# =================================

@app.route("/api/jobs", methods=["GET"])
def api_get_jobs():

    jobs = Job.query.order_by(
        Job.created_at.desc()
    ).all()

    jobs_data = []

    for job in jobs:

        jobs_data.append({

            "id": job.id,
            "title": job.title,
            "company": job.company,
            "location": job.location,
            "salary": job.salary,
            "description": job.description,

            "created_at": (
                job.created_at.isoformat()
                if job.created_at else None
            )

        })

    return jsonify({

        "success": True,
        "count": len(jobs_data),
        "jobs": jobs_data

    }), 200


# =================================
# REST API - GET SINGLE JOB
# =================================

@app.route("/api/jobs/<int:job_id>", methods=["GET"])
def api_get_job(job_id):

    job = db.session.get(
        Job,
        job_id
    )

    if job is None:

        return jsonify({

            "success": False,
            "message": "Job not found"

        }), 404

    return jsonify({

        "success": True,

        "job": {

            "id": job.id,
            "title": job.title,
            "company": job.company,
            "location": job.location,
            "salary": job.salary,
            "description": job.description,

            "created_at": (
                job.created_at.isoformat()
                if job.created_at else None
            )

        }

    }), 200


# =================================
# REST API - USER REGISTRATION
# =================================

@app.route("/api/register", methods=["POST"])
def api_register():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):

        return jsonify({

            "success": False,
            "message": "Valid JSON object is required"

        }), 400

    name = data.get("name")
    email = data.get("email")
    password = data.get("password")

    if not all(
        isinstance(value, str)
        for value in [name, email, password]
    ):

        return jsonify({

            "success": False,
            "message": "Name, email and password must be strings"

        }), 400

    name = name.strip()
    email = email.strip().lower()

    if not name or not email or not password:

        return jsonify({

            "success": False,
            "message": "Name, email and password are required"

        }), 400

    if len(name) > 100 or len(email) > 120:

        return jsonify({

            "success": False,
            "message": "Name or email exceeds the allowed length"

        }), 400

    if len(password) < 8:

        return jsonify({

            "success": False,
            "message": "Password must be at least 8 characters"

        }), 400

    existing_user = User.query.filter_by(
        email=email
    ).first()

    if existing_user:

        return jsonify({

            "success": False,
            "message": "Email already registered"

        }), 409

    new_user = User(
        name=name,
        email=email,
        password=generate_password_hash(password)
    )

    db.session.add(new_user)

    db.session.commit()

    return jsonify({

        "success": True,
        "message": "Registration successful",

        "user": {

            "id": new_user.id,
            "name": new_user.name,
            "email": new_user.email

        }

    }), 201


# =================================
# REST API - USER LOGIN
# =================================

@app.route("/api/login", methods=["POST"])
@limiter.limit("5 per minute")
def api_login():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):

        return jsonify({

            "success": False,
            "message": "Valid JSON object is required"

        }), 400

    email = data.get("email")
    password = data.get("password")

    if not isinstance(email, str) or not isinstance(password, str):

        return jsonify({

            "success": False,
            "message": "Email and password must be strings"

        }), 400

    email = email.strip().lower()

    if not email or not password:

        return jsonify({

            "success": False,
            "message": "Email and password are required"

        }), 400

    user = User.query.filter_by(
        email=email
    ).first()

    if not user or not check_password_hash(
        user.password,
        password
    ):

        return jsonify({

            "success": False,
            "message": "Invalid email or password"

        }), 401

    login_user(user)

    return jsonify({

        "success": True,
        "message": "Login successful",

        "user": {

            "id": user.id,
            "name": user.name,
            "email": user.email,
            "is_admin": user.is_admin

        }

    }), 200


# =================================
# REST API - APPLY FOR JOB
# =================================

@app.route("/api/applications", methods=["POST"])
@login_required
def api_apply_job():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):

        return jsonify({

            "success": False,
            "message": "Valid JSON object is required"

        }), 400

    job_id = data.get("job_id")

    if (
        isinstance(job_id, bool)
        or not isinstance(job_id, int)
        or job_id <= 0
    ):

        return jsonify({

            "success": False,
            "message": "A valid positive integer job ID is required"

        }), 400

    if current_user.is_admin:

        return jsonify({

            "success": False,
            "message": "Admin accounts cannot apply for jobs"

        }), 403

    job = db.session.get(
        Job,
        job_id
    )

    if not job:

        return jsonify({

            "success": False,
            "message": "Job not found"

        }), 404

    existing_application = Application.query.filter_by(
        user_id=current_user.id,
        job_id=job.id
    ).first()

    if existing_application:

        return jsonify({

            "success": False,
            "message": "Already applied for this job"

        }), 409

    application = Application(
        user_id=current_user.id,
        job_id=job.id
    )

    try:

        db.session.add(application)

        db.session.commit()

    except IntegrityError:

        db.session.rollback()

        return jsonify({

            "success": False,
            "message": "Already applied for this job"

        }), 409

    return jsonify({

        "success": True,
        "message": "Application submitted successfully",

        "application": {

            "id": application.id,
            "job_id": application.job_id,
            "status": application.status

        }

    }), 201


# =================================
# REST API - MY APPLICATIONS
# =================================

@app.route("/api/my-applications", methods=["GET"])
@login_required
def api_my_applications():

    if current_user.is_admin:

        return jsonify({

            "success": False,
            "message": "Candidate access only"

        }), 403

    applications = Application.query.filter_by(
        user_id=current_user.id
    ).order_by(
        Application.applied_at.desc()
    ).all()

    applications_data = []

    for application in applications:

        applications_data.append({

            "application_id": application.id,
            "job_id": application.job.id,
            "job_title": application.job.title,
            "company": application.job.company,
            "location": application.job.location,
            "status": application.status,

            "applied_at": (
                application.applied_at.isoformat()
                if application.applied_at else None
            )

        })

    return jsonify({

        "success": True,
        "count": len(applications_data),
        "applications": applications_data

    }), 200


# =================================
# REST API - ADMIN APPLICATIONS
# =================================

@app.route("/api/admin/applications", methods=["GET"])
@login_required
def api_admin_applications():

    if not current_user.is_admin:

        return jsonify({

            "success": False,
            "message": "Admin access required"

        }), 403

    applications = Application.query.order_by(
        Application.applied_at.desc()
    ).all()

    applications_data = []

    for application in applications:

        applications_data.append({

            "application_id": application.id,
            "candidate_name": application.applicant.name,
            "candidate_email": application.applicant.email,
            "job_id": application.job.id,
            "job_title": application.job.title,
            "company": application.job.company,
            "status": application.status,

            "applied_at": (
                application.applied_at.isoformat()
                if application.applied_at else None
            )

        })

    return jsonify({

        "success": True,
        "count": len(applications_data),
        "applications": applications_data

    }), 200


# =================================
# REST API - UPDATE APPLICATION STATUS
# =================================

@app.route(
    "/api/admin/applications/<int:application_id>",
    methods=["PATCH"]
)
@login_required
def api_update_application_status(application_id):

    if not current_user.is_admin:

        return jsonify({

            "success": False,
            "message": "Admin access required"

        }), 403

    data = request.get_json(silent=True)

    if not isinstance(data, dict) or "status" not in data:

        return jsonify({

            "success": False,
            "message": "Status is required"

        }), 400

    new_status = data["status"]

    allowed_statuses = [
        "Applied",
        "Shortlisted",
        "Rejected"
    ]

    if (
        not isinstance(new_status, str)
        or new_status not in allowed_statuses
    ):

        return jsonify({

            "success": False,
            "message": "Invalid status"

        }), 400

    application = db.session.get(
        Application,
        application_id
    )

    if application is None:

        return jsonify({

            "success": False,
            "message": "Application not found"

        }), 404

    application.status = new_status

    db.session.commit()

    return jsonify({

        "success": True,
        "message": "Application status updated successfully",

        "application": {

            "application_id": application.id,
            "status": application.status

        }

    }), 200


# =================================
# RUN APPLICATION
# =================================

if __name__ == "__main__":

    debug_mode = os.environ.get(
        "FLASK_DEBUG", "0"
    ) == "1"

    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000)),
        debug=debug_mode
    )

import os
import logging
from datetime import datetime

import numpy as np
import pandas as pd
from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    session,
    jsonify,
    send_file,
)
from flask_session import Session
from werkzeug.utils import secure_filename

from config import config # type: ignore

# ============================================================
# APP INITIALIZATION
# ============================================================

app = Flask(__name__)
app.config.from_object(config["development"])

# Always use normalized absolute folders. This avoids malformed Windows paths
# and works the same way locally and on Render/Linux.
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
app.config["UPLOAD_FOLDER"] = os.path.normpath(
    app.config["UPLOAD_FOLDER"]
    if os.path.isabs(app.config["UPLOAD_FOLDER"])
    else os.path.join(BASE_DIR, app.config["UPLOAD_FOLDER"])
)
app.config["OUTPUT_FOLDER"] = os.path.normpath(
    app.config["OUTPUT_FOLDER"]
    if os.path.isabs(app.config["OUTPUT_FOLDER"])
    else os.path.join(BASE_DIR, app.config["OUTPUT_FOLDER"])
)

# Server-side sessions
Session(app)

# Required directories
os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
os.makedirs(app.config["OUTPUT_FOLDER"], exist_ok=True)
os.makedirs("logs", exist_ok=True)
os.makedirs("./flask_session", exist_ok=True)

# Logging
logging.basicConfig(
    level=logging.DEBUG if app.config["DEBUG"] else logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

ALLOWED_EXTENSIONS = {"csv", "xlsx", "xls"}


# ============================================================
# DATABASE
# ============================================================

try:
    from database.db import SessionLocal, init_db, test_connection # type: ignore
    from database.models import User, UploadHistory, AnalysisResult # type: ignore
except Exception as e:
    logger.exception("Database modules could not be imported: %s", e)
    SessionLocal = None
    User = None
    UploadHistory = None
    AnalysisResult = None

    def test_connection():
        return False

    def init_db():
        return False


def initialize_database():
    """Check MySQL and create/verify SQLAlchemy tables."""
    print("\n" + "=" * 55)
    print("Checking DataInsight database...")
    print("=" * 55)

    try:
        if test_connection():
            print("✅ MySQL connection successful!")
            if init_db():
                print("✅ Database tables created/verified!")
                return True

            print("❌ Database table initialization failed!")
            return False

        print("❌ MySQL connection failed!")
        print("Check MySQL service and your .env DB settings.")
        return False

    except Exception as e:
        logger.exception("Database initialization error: %s", e)
        print(f"❌ Database initialization error: {e}")
        return False


# ============================================================
# HELPERS
# ============================================================

def allowed_file(filename):
    return (
        bool(filename)
        and "." in filename
        and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
    )


def load_dataframe(filepath):
    """Load CSV/XLS/XLSX into pandas."""
    extension = filepath.rsplit(".", 1)[1].lower()

    if extension == "csv":
        return pd.read_csv(filepath)

    return pd.read_excel(filepath)


def get_file_info(filepath):
    try:
        df = load_dataframe(filepath)

        missing_values = {
            str(col): int(df[col].isnull().sum())
            for col in df.columns
        }

        return {
            "rows": int(len(df)),
            "columns": int(len(df.columns)),
            "column_names": [str(col) for col in df.columns],
            "dtypes": {str(k): str(v) for k, v in df.dtypes.items()},
            "missing_values": missing_values,
            "duplicate_rows": int(df.duplicated().sum()),
        }

    except Exception as e:
        logger.exception("Error reading file: %s", e)
        return None


def get_preview_data(filepath, rows=100):
    try:
        df = load_dataframe(filepath).head(rows)

        preview_html = df.to_html(
            classes="table table-striped table-hover",
            index=False,
        )

        return {
            "html": preview_html,
            "columns": [str(col) for col in df.columns],
            "rows": int(len(df)),
        }

    except Exception as e:
        logger.exception("Error generating preview: %s", e)
        return None


def get_json_data():
    """Safely read JSON request body."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return {}
    return data


# ============================================================
# MAIN ROUTES
# ============================================================

@app.route("/")
def index():
    """Render the home page with only the current user's latest upload."""
    latest_upload = None

    # Only query upload history for an authenticated user.
    # This prevents demo/test files or another user's uploads from
    # appearing on the homepage.
    if session.get("user_id") and SessionLocal and UploadHistory:
        db = None
        try:
            db = SessionLocal()
            latest_upload = (
                db.query(UploadHistory)
                .filter(
                    UploadHistory.user_id == int(session["user_id"])
                )
                .order_by(UploadHistory.uploaded_at.desc())
                .first()
            )
        except Exception as e:
            logger.exception("Error loading latest upload for home page: %s", e)
            latest_upload = None
        finally:
            if db:
                db.close()

    return render_template(
        "index.html",
        app_name=app.config["APP_NAME"],
        version=app.config["APP_VERSION"],
        latest_upload=latest_upload,
    )


@app.route("/upload", methods=["GET", "POST"])
def upload():
    if request.method == "POST":

        if "file" not in request.files:
            flash("No file selected", "error")
            return redirect(request.url)

        file = request.files["file"]

        if not file.filename:
            flash("No file selected", "error")
            return redirect(request.url)

        if not allowed_file(file.filename):
            flash(
                f"File type not allowed. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}",
                "error",
            )
            return redirect(request.url)

        filepath = None
        db = None

        try:
            original_filename = secure_filename(file.filename)
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
            unique_filename = f"{timestamp}_{original_filename}"

            filepath = os.path.join(
                app.config["UPLOAD_FOLDER"],
                unique_filename,
            )

            file.save(filepath)

            file_info = get_file_info(filepath)

            if not file_info:
                if os.path.exists(filepath):
                    os.remove(filepath)

                flash("Error reading file. Please check file format.", "error")
                return redirect(request.url)

            preview_data = get_preview_data(filepath)

            if not preview_data:
                if os.path.exists(filepath):
                    os.remove(filepath)

                flash("Error generating preview. Please check file content.", "error")
                return redirect(request.url)

            # Save file information in Flask session
            session["current_file"] = {
                "filename": unique_filename,
                "original_name": original_filename,
                "filepath": os.path.normpath(filepath),
                "file_info": file_info,
                "preview_data": preview_data,
                "upload_time": datetime.now().isoformat(),
            }

            # Save upload history to MySQL when a user is logged in
            upload_id = None

            if session.get("user_id") and SessionLocal and UploadHistory:
                db = SessionLocal()

                upload_record = UploadHistory(
                    user_id=int(session["user_id"]),
                    filename=unique_filename,
                    original_filename=original_filename,
                    file_size=os.path.getsize(filepath),
                    file_type=original_filename.rsplit(".", 1)[1].lower(),
                    rows_count=file_info["rows"],
                    columns_count=file_info["columns"],
                    filepath=os.path.normpath(filepath),
                    status="uploaded",
                    uploaded_at=datetime.utcnow(),
                )

                db.add(upload_record)
                db.commit()
                db.refresh(upload_record)

                upload_id = upload_record.id
                db.close()
                db = None

                session["current_file"]["upload_id"] = upload_id

            flash(
                f'File "{original_filename}" uploaded successfully!',
                "success",
            )

            return redirect(url_for("dashboard"))

        except Exception as e:
            if db:
                try:
                    db.rollback()
                    db.close()
                except Exception:
                    pass

            logger.exception("Upload error: %s", e)

            if filepath and os.path.exists(filepath):
                try:
                    os.remove(filepath)
                except Exception:
                    pass

            flash(f"Error uploading file: {str(e)}", "error")
            return redirect(request.url)

    return render_template(
        "upload.html",
        app_name=app.config["APP_NAME"],
    )


@app.route("/dashboard")
def dashboard():
    if "current_file" not in session:
        flash("Please upload a dataset first.", "warning")
        return redirect(url_for("upload"))

    return render_template(
        "dashboard.html",
        app_name=app.config["APP_NAME"],
        file_data=session["current_file"],
    )


@app.route("/preview")
def preview():
    if "current_file" not in session:
        return jsonify(
            {"success": False, "error": "No file uploaded"}
        ), 400

    file_data = session["current_file"]

    return jsonify(
        {
            "success": True,
            "file_info": file_data["file_info"],
            "preview_data": file_data["preview_data"],
        }
    )



@app.route("/download_current_file")
def download_current_file():
    """Download the current user's uploaded file safely."""
    current_file = session.get("current_file")
    if not current_file:
        return jsonify({"error": "No file is currently selected."}), 404

    filepath = current_file.get("filepath")
    if not filepath:
        return jsonify({"error": "File path is missing from the current session."}), 404

    # Normalize the path and recover files saved with an old/malformed path.
    filepath = os.path.normpath(filepath)

    if not os.path.isfile(filepath):
        # If an old session contains a bad absolute path, only use its filename
        # inside our configured upload directory. Never trust arbitrary paths.
        basename = os.path.basename(filepath)
        safe_candidate = os.path.normpath(
            os.path.join(app.config["UPLOAD_FOLDER"], basename)
        )

        upload_root = os.path.abspath(app.config["UPLOAD_FOLDER"])
        candidate_abs = os.path.abspath(safe_candidate)

        if not (
            candidate_abs == upload_root
            or candidate_abs.startswith(upload_root + os.sep)
        ):
            return jsonify({"error": "Invalid uploaded file path."}), 400

        if os.path.isfile(safe_candidate):
            filepath = safe_candidate
        else:
            return jsonify({
                "error": "The uploaded file could not be found on this computer."
            }), 404

    download_name = current_file.get("original_name") or current_file.get("filename")

    # If the user is logged in and this upload has a DB record, verify ownership.
    upload_id = current_file.get("upload_id")
    if session.get("user_id") and SessionLocal and UploadHistory:
        db = SessionLocal()
        try:
            record = None

            if upload_id:
                record = (
                    db.query(UploadHistory)
                    .filter(
                        UploadHistory.id == int(upload_id),
                        UploadHistory.user_id == int(session["user_id"]),
                    )
                    .first()
                )

            # Fallback for older sessions that do not have upload_id.
            if not record:
                record = (
                    db.query(UploadHistory)
                    .filter(
                        UploadHistory.user_id == int(session["user_id"]),
                        UploadHistory.filename == current_file.get("filename"),
                    )
                    .first()
                )

            if not record:
                return jsonify({
                    "error": "You are not allowed to download this file."
                }), 403

            download_name = record.original_filename or record.filename
        finally:
            db.close()

    if not download_name:
        download_name = os.path.basename(filepath)

    return send_file(
        filepath,
        as_attachment=True,
        download_name=download_name,
    )


@app.route("/clear_session")
def clear_session():
    session.pop("current_file", None)
    flash("Session cleared. Upload a new dataset.", "info")
    return redirect(url_for("upload"))


@app.route("/about")
def about():
    return render_template(
        "about.html",
        app_name=app.config["APP_NAME"],
    )


# ============================================================
# CLEANING / CHART PAGES
# ============================================================

@app.route("/cleaning")
def cleaning():
    if "current_file" not in session:
        flash("Please upload a dataset first.", "warning")
        return redirect(url_for("upload"))

    return render_template(
        "cleaning.html",
        app_name=app.config["APP_NAME"],
        file_data=session["current_file"],
    )


@app.route("/charts")
def charts():
    if "current_file" not in session:
        flash("Please upload a dataset first.", "warning")
        return redirect(url_for("upload"))

    return render_template(
        "charts.html",
        app_name=app.config["APP_NAME"],
        file_data=session["current_file"],
    )


# ============================================================
# API AUTHENTICATION
# ============================================================

@app.route("/api/register", methods=["POST"])
def api_register():
    """JSON registration endpoint used by the frontend."""
    try:
        from utils.auth import ( # type: ignore
            validate_username,
            validate_email,
            validate_password,
            hash_password,
        )

        data = get_json_data()

        username = str(data.get("username", "")).strip()
        email = str(data.get("email", "")).strip()
        full_name = str(data.get("full_name", "")).strip()
        password = str(data.get("password", ""))
        confirm_password = str(
            data.get("confirm_password", data.get("confirmPassword", ""))
        )

        if not username or not email or not password:
            return jsonify(
                {
                    "success": False,
                    "message": "Username, email and password are required.",
                }
            ), 400

        # Some frontends do not send confirm_password.
        if confirm_password and password != confirm_password:
            return jsonify(
                {
                    "success": False,
                    "message": "Passwords do not match.",
                }
            ), 400

        if not validate_username(username):
            return jsonify(
                {
                    "success": False,
                    "message": "Invalid username. Use 3-50 characters (letters, numbers, underscores).",
                }
            ), 400

        if not validate_email(email):
            return jsonify(
                {
                    "success": False,
                    "message": "Invalid email format.",
                }
            ), 400

        is_valid, msg = validate_password(password)

        if not is_valid:
            return jsonify(
                {
                    "success": False,
                    "message": msg,
                }
            ), 400

        if not SessionLocal:
            return jsonify(
                {
                    "success": False,
                    "message": "Database connection unavailable.",
                }
            ), 500

        db = SessionLocal()

        try:
            existing_username = (
                db.query(User)
                .filter(User.username == username)
                .first()
            )

            if existing_username:
                return jsonify(
                    {
                        "success": False,
                        "message": "Username already taken.",
                    }
                ), 409

            existing_email = (
                db.query(User)
                .filter(User.email == email)
                .first()
            )

            if existing_email:
                return jsonify(
                    {
                        "success": False,
                        "message": "Email already registered.",
                    }
                ), 409

            user = User(
                username=username,
                email=email,
                full_name=full_name or username,
                password_hash=hash_password(password),
            )

            db.add(user)
            db.commit()
            db.refresh(user)

            return jsonify(
                {
                    "success": True,
                    "message": "Account created successfully. Please login.",
                    "user": {
                        "id": user.id,
                        "username": user.username,
                        "email": user.email,
                        "full_name": user.full_name,
                    },
                }
            ), 201

        except Exception:
            db.rollback()
            raise

        finally:
            db.close()

    except Exception as e:
        logger.exception("API register error: %s", e)

        return jsonify(
            {
                "success": False,
                "message": "Registration failed.",
                "error": str(e),
            }
        ), 500


@app.route("/api/login", methods=["POST"])
def api_login():
    """JSON login endpoint used by the frontend."""
    try:
        from utils.auth import verify_password # type: ignore

        data = get_json_data()

        username = str(
            data.get("username", data.get("email", ""))
        ).strip()
        password = str(data.get("password", ""))

        if not username or not password:
            return jsonify(
                {
                    "success": False,
                    "message": "Username/email and password are required.",
                }
            ), 400

        if not SessionLocal:
            return jsonify(
                {
                    "success": False,
                    "message": "Database connection unavailable.",
                }
            ), 500

        db = SessionLocal()

        try:
            user = (
                db.query(User)
                .filter(
                    (User.username == username)
                    | (User.email == username)
                )
                .first()
            )

            if not user or not verify_password(
                password,
                user.password_hash,
            ):
                return jsonify(
                    {
                        "success": False,
                        "message": "Invalid username/email or password.",
                    }
                ), 401

            if hasattr(user, "is_active") and not bool(user.is_active):
                return jsonify(
                    {
                        "success": False,
                        "message": "This account is inactive.",
                    }
                ), 403

            user.last_login = datetime.utcnow()
            db.commit()

            session["user_id"] = user.id
            session["username"] = user.username

            return jsonify(
                {
                    "success": True,
                    "message": "Login successful.",
                    "user": {
                        "id": user.id,
                        "username": user.username,
                        "email": user.email,
                        "full_name": user.full_name,
                    },
                }
            ), 200

        finally:
            db.close()

    except Exception as e:
        logger.exception("API login error: %s", e)

        return jsonify(
            {
                "success": False,
                "message": "Login failed.",
                "error": str(e),
            }
        ), 500


# ============================================================
# NORMAL AUTH PAGES
# ============================================================

@app.route("/login", methods=["GET", "POST"])
def login():
    """Login page. Also supports normal HTML form POST."""
    if "user_id" in session:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if not username or not password:
            flash("Username and password required", "error")
            return render_template(
                "login.html",
                app_name=app.config["APP_NAME"],
            )

        try:
            from utils.auth import verify_password # type: ignore

            db = SessionLocal()

            try:
                user = (
                    db.query(User)
                    .filter(
                        (User.username == username)
                        | (User.email == username)
                    )
                    .first()
                )

                if not user or not verify_password(
                    password,
                    user.password_hash,
                ):
                    flash("Invalid username or password", "error")
                    return render_template(
                        "login.html",
                        app_name=app.config["APP_NAME"],
                    )

                user.last_login = datetime.utcnow()
                db.commit()

                session["user_id"] = user.id
                session["username"] = user.username

                flash(
                    f"Welcome back, {user.username}!",
                    "success",
                )
                return redirect(url_for("dashboard"))

            finally:
                db.close()

        except Exception as e:
            logger.exception("Login error: %s", e)
            flash(f"Login failed: {str(e)}", "error")
            return render_template(
                "login.html",
                app_name=app.config["APP_NAME"],
            )

    return render_template(
        "login.html",
        app_name=app.config["APP_NAME"],
    )


@app.route("/register", methods=["GET", "POST"])
def register():
    """Registration page. Also supports normal HTML form POST."""
    if "user_id" in session:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip()
        full_name = request.form.get("full_name", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not username or not email or not password:
            flash("All required fields are required", "error")
            return render_template(
                "register.html",
                app_name=app.config["APP_NAME"],
            )

        if password != confirm_password:
            flash("Passwords do not match", "error")
            return render_template(
                "register.html",
                app_name=app.config["APP_NAME"],
            )

        try:
            from utils.auth import ( # type: ignore
                validate_username,
                validate_email,
                validate_password,
                hash_password,
            )

            if not validate_username(username):
                flash(
                    "Invalid username. Use 3-50 characters (letters, numbers, underscores)",
                    "error",
                )
                return render_template(
                    "register.html",
                    app_name=app.config["APP_NAME"],
                )

            if not validate_email(email):
                flash("Invalid email format", "error")
                return render_template(
                    "register.html",
                    app_name=app.config["APP_NAME"],
                )

            is_valid, msg = validate_password(password)

            if not is_valid:
                flash(msg, "error")
                return render_template(
                    "register.html",
                    app_name=app.config["APP_NAME"],
                )

            db = SessionLocal()

            try:
                existing_username = (
                    db.query(User)
                    .filter(User.username == username)
                    .first()
                )

                if existing_username:
                    flash("Username already taken", "error")
                    return render_template(
                        "register.html",
                        app_name=app.config["APP_NAME"],
                    )

                existing_email = (
                    db.query(User)
                    .filter(User.email == email)
                    .first()
                )

                if existing_email:
                    flash("Email already registered", "error")
                    return render_template(
                        "register.html",
                        app_name=app.config["APP_NAME"],
                    )

                user = User(
                    username=username,
                    email=email,
                    full_name=full_name or username,
                    password_hash=hash_password(password),
                )

                db.add(user)
                db.commit()

                flash(
                    "Account created successfully! Please login.",
                    "success",
                )
                return redirect(url_for("login"))

            except Exception:
                db.rollback()
                raise

            finally:
                db.close()

        except Exception as e:
            logger.exception("Register error: %s", e)
            flash(f"Registration failed: {str(e)}", "error")
            return render_template(
                "register.html",
                app_name=app.config["APP_NAME"],
            )

    return render_template(
        "register.html",
        app_name=app.config["APP_NAME"],
    )


@app.route("/profile")
def profile():
    if "user_id" not in session:
        flash("Please login to view profile", "warning")
        return redirect(url_for("login"))

    try:
        db = SessionLocal()

        try:
            user = (
                db.query(User)
                .filter(User.id == session["user_id"])
                .first()
            )

            if not user:
                session.clear()
                flash(
                    "User not found. Please login again.",
                    "error",
                )
                return redirect(url_for("login"))

            return render_template(
                "profile.html",
                app_name=app.config["APP_NAME"],
                user=user,
            )

        finally:
            db.close()

    except Exception as e:
        logger.exception("Profile error: %s", e)
        flash("Error loading profile", "error")
        return redirect(url_for("dashboard"))


@app.route("/history")
def history():
    if "user_id" not in session:
        flash("Please login to view history", "warning")
        return redirect(url_for("login"))

    try:
        db = SessionLocal()

        try:
            records = (
                db.query(UploadHistory)
                .filter(
                    UploadHistory.user_id == session["user_id"]
                )
                .order_by(UploadHistory.uploaded_at.desc())
                .all()
            )

            return render_template(
                "history.html",
                app_name=app.config["APP_NAME"],
                history=records,
            )

        finally:
            db.close()

    except Exception as e:
        logger.exception("History error: %s", e)
        flash("Error loading history", "error")
        return redirect(url_for("dashboard"))


@app.route("/logout")
def logout():
    session.pop("user_id", None)
    session.pop("username", None)
    session.pop("current_file", None)

    flash("You have been logged out.", "info")
    return redirect(url_for("index"))


# ============================================================
# API - UPLOAD INFORMATION
# ============================================================

@app.route("/api/upload_history")
def api_upload_history():
    if "user_id" not in session:
        return jsonify(
            {
                "success": False,
                "error": "Login required",
            }
        ), 401

    try:
        db = SessionLocal()

        try:
            records = (
                db.query(UploadHistory)
                .filter(
                    UploadHistory.user_id == session["user_id"]
                )
                .order_by(UploadHistory.uploaded_at.desc())
                .all()
            )

            return jsonify(
                {
                    "success": True,
                    "uploads": [
                        record.to_dict()
                        for record in records
                    ],
                }
            )

        finally:
            db.close()

    except Exception as e:
        logger.exception("Upload history API error: %s", e)

        return jsonify(
            {
                "success": False,
                "error": str(e),
            }
        ), 500


# ============================================================
# API - DATA CLEANING (FIXED)
# ============================================================

@app.route("/api/remove_duplicates", methods=["POST"])
def api_remove_duplicates():
    """Remove duplicate rows from the current dataset."""
    print("🔵 API called: /api/remove_duplicates")
    
    if "current_file" not in session:
        return jsonify(
            {"success": False, "error": "No file uploaded. Please upload a dataset first."}
        ), 400

    try:
        filepath = session["current_file"]["filepath"]
        print(f"📁 File path: {filepath}")

        if not os.path.exists(filepath):
            return jsonify(
                {"success": False, "error": f"File not found: {filepath}"}
            ), 404

        # Read the file
        df = load_dataframe(filepath)

        before = int(len(df))
        df = df.drop_duplicates()
        after = int(len(df))
        removed = before - after

        # Save back
        if filepath.endswith(".csv"):
            df.to_csv(filepath, index=False)
        else:
            df.to_excel(filepath, index=False)

        # Update session
        file_info = get_file_info(filepath)
        preview_data = get_preview_data(filepath)
        session["current_file"]["file_info"] = file_info
        session["current_file"]["preview_data"] = preview_data

        print(f"✅ Removed {removed} duplicates")

        return jsonify(
            {
                "success": True,
                "removed": removed,
                "file_info": file_info,
                "message": f"Successfully removed {removed} duplicate rows!",
            }
        )

    except Exception as e:
        logger.exception("Remove duplicates error: %s", e)
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/handle_missing", methods=["POST"])
def api_handle_missing():
    """Handle missing values using various strategies."""
    print("🔵 API called: /api/handle_missing")

    if "current_file" not in session:
        return jsonify(
            {"success": False, "error": "No file uploaded. Please upload a dataset first."}
        ), 400

    try:
        data = get_json_data()
        strategy = data.get("strategy", "drop")
        fill_value = data.get("fill_value")

        filepath = session["current_file"]["filepath"]

        if not os.path.exists(filepath):
            return jsonify(
                {"success": False, "error": f"File not found: {filepath}"}
            ), 404

        # Read the file
        df = load_dataframe(filepath)

        before_missing = int(df.isnull().sum().sum())

        # Apply strategy
        if strategy == "drop":
            df = df.dropna()
        elif strategy == "drop_columns":
            df = df.dropna(axis=1)
        elif strategy == "mean":
            numeric_cols = df.select_dtypes(include=[np.number]).columns
            for col in numeric_cols:
                if not df[col].isnull().all():
                    df[col] = df[col].fillna(df[col].mean())
        elif strategy == "median":
            numeric_cols = df.select_dtypes(include=[np.number]).columns
            for col in numeric_cols:
                if not df[col].isnull().all():
                    df[col] = df[col].fillna(df[col].median())
        elif strategy == "mode":
            for col in df.columns:
                mode_val = df[col].mode()
                if not mode_val.empty:
                    df[col] = df[col].fillna(mode_val[0])
        elif strategy == "fill":
            if fill_value:
                try:
                    fill_value = float(fill_value)
                except (ValueError, TypeError):
                    pass  # Keep as string
                df = df.fillna(fill_value)
            else:
                df = df.fillna(0)
        elif strategy == "forward":
            df = df.fillna(method="ffill")
        elif strategy == "backward":
            df = df.fillna(method="bfill")
        else:
            return jsonify(
                {"success": False, "error": f"Unknown strategy: {strategy}"}
            ), 400

        after_missing = int(df.isnull().sum().sum())
        fixed = before_missing - after_missing

        # Save back
        if filepath.endswith(".csv"):
            df.to_csv(filepath, index=False)
        else:
            df.to_excel(filepath, index=False)

        # Update session
        file_info = get_file_info(filepath)
        preview_data = get_preview_data(filepath)
        session["current_file"]["file_info"] = file_info
        session["current_file"]["preview_data"] = preview_data

        print(f"✅ Fixed {fixed} missing values")

        return jsonify(
            {
                "success": True,
                "fixed": fixed,
                "before": before_missing,
                "after": after_missing,
                "file_info": file_info,
                "message": f"Successfully fixed {fixed} missing values!",
            }
        )

    except Exception as e:
        logger.exception("Handle missing error: %s", e)
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/remove_outliers", methods=["POST"])
def api_remove_outliers():
    """Remove outliers from a numeric column."""
    print("🔵 API called: /api/remove_outliers")

    if "current_file" not in session:
        return jsonify(
            {"success": False, "error": "No file uploaded. Please upload a dataset first."}
        ), 400

    try:
        data = get_json_data()
        column = data.get("column")
        method = data.get("method", "iqr")
        threshold = float(data.get("threshold", 1.5))

        if not column:
            return jsonify(
                {"success": False, "error": "Column name required"}
            ), 400

        filepath = session["current_file"]["filepath"]

        if not os.path.exists(filepath):
            return jsonify(
                {"success": False, "error": f"File not found: {filepath}"}
            ), 404

        # Read the file
        df = load_dataframe(filepath)

        if column not in df.columns:
            return jsonify(
                {"success": False, "error": f'Column "{column}" not found'}
            ), 404

        if not pd.api.types.is_numeric_dtype(df[column]):
            return jsonify(
                {"success": False, "error": f'Column "{column}" is not numeric'}
            ), 400

        before = int(len(df))

        # Remove outliers
        if method == "iqr":
            Q1 = df[column].quantile(0.25)
            Q3 = df[column].quantile(0.75)
            IQR = Q3 - Q1
            lower_bound = Q1 - threshold * IQR
            upper_bound = Q3 + threshold * IQR
            df = df[(df[column] >= lower_bound) & (df[column] <= upper_bound)]
        elif method == "zscore":
            mean = df[column].mean()
            std = df[column].std()
            if std == 0:
                return jsonify(
                    {"success": False, "error": "Column has zero standard deviation"}
                ), 400
            df = df[abs((df[column] - mean) / std) <= threshold]
        else:
            return jsonify(
                {"success": False, "error": f"Unknown method: {method}"}
            ), 400

        after = int(len(df))
        removed = before - after

        # Save back
        if filepath.endswith(".csv"):
            df.to_csv(filepath, index=False)
        else:
            df.to_excel(filepath, index=False)

        # Update session
        file_info = get_file_info(filepath)
        preview_data = get_preview_data(filepath)
        session["current_file"]["file_info"] = file_info
        session["current_file"]["preview_data"] = preview_data

        print(f"✅ Removed {removed} outliers from '{column}'")

        return jsonify(
            {
                "success": True,
                "removed": removed,
                "before": before,
                "after": after,
                "file_info": file_info,
                "message": f'Successfully removed {removed} outliers from "{column}"!',
            }
        )

    except Exception as e:
        logger.exception("Remove outliers error: %s", e)
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/clean_columns", methods=["POST"])
def api_clean_columns():
    """Clean column names: strip, replace spaces, remove special chars, lowercase."""
    print("🔵 API called: /api/clean_columns")

    if "current_file" not in session:
        return jsonify(
            {"success": False, "error": "No file uploaded. Please upload a dataset first."}
        ), 400

    try:
        filepath = session["current_file"]["filepath"]

        if not os.path.exists(filepath):
            return jsonify(
                {"success": False, "error": f"File not found: {filepath}"}
            ), 404

        # Read the file
        df = load_dataframe(filepath)

        original = [str(col) for col in df.columns]

        # Clean column names
        df.columns = df.columns.str.strip()
        df.columns = df.columns.str.replace(" ", "_")
        df.columns = df.columns.str.replace(r"[^a-zA-Z0-9_]", "", regex=True)
        df.columns = df.columns.str.lower()

        new = [str(col) for col in df.columns]
        changed = sum(1 for o, n in zip(original, new) if o != n)

        # Save back
        if filepath.endswith(".csv"):
            df.to_csv(filepath, index=False)
        else:
            df.to_excel(filepath, index=False)

        # Update session
        file_info = get_file_info(filepath)
        preview_data = get_preview_data(filepath)
        session["current_file"]["file_info"] = file_info
        session["current_file"]["preview_data"] = preview_data

        print(f"✅ Cleaned {changed} column names")

        return jsonify(
            {
                "success": True,
                "changed": changed,
                "original": original,
                "new": new,
                "file_info": file_info,
                "message": f"Successfully cleaned {changed} column names!",
            }
        )

    except Exception as e:
        logger.exception("Clean columns error: %s", e)
        return jsonify({"success": False, "error": str(e)}), 500


# ============================================================
# API - CHARTS
# ============================================================

@app.route("/api/create_chart", methods=["POST"])
def api_create_chart():
    if "current_file" not in session:
        return jsonify(
            {
                "success": False,
                "error": "No file uploaded",
            }
        ), 400

    try:
        data = get_json_data()

        chart_type = data.get("chart_type")
        x_column = data.get("x_column")
        y_column = data.get("y_column")
        color_column = data.get("color_column")
        size_column = data.get("size_column")
        title = data.get("title")
        column = data.get("column")

        filepath = session["current_file"]["filepath"]
        df = load_dataframe(filepath)

        from analysis.charts import ( # type: ignore
            create_bar_chart,
            create_line_chart,
            create_pie_chart,
            create_histogram,
            create_scatter_plot,
            create_box_plot,
            create_violin_plot,
            create_heatmap,
            create_area_chart,
            create_bubble_chart,
        )

        chart_json = None
        chart_title = title

        if chart_type == "bar":
            chart_json = create_bar_chart(
                df,
                x_column,
                y_column,
                title,
                color_column,
            )

            if not chart_title:
                chart_title = f"Bar Chart: {x_column}"
                if y_column:
                    chart_title += f" vs {y_column}"

        elif chart_type == "line":
            y_columns = [y_column] if y_column else []

            if color_column and color_column in df.columns:
                y_columns = [color_column]

            chart_json = create_line_chart(
                df,
                x_column,
                y_columns or [x_column],
                title,
            )

            if not chart_title:
                chart_title = f"Line Chart: {x_column}"

        elif chart_type == "pie":
            col = column or x_column or y_column

            if not col:
                return jsonify(
                    {
                        "success": False,
                        "error": "Column required for pie chart",
                    }
                ), 400

            chart_json = create_pie_chart(
                df,
                col,
                title,
            )

            if not chart_title:
                chart_title = f"Pie Chart: {col}"

        elif chart_type == "histogram":
            col = x_column or column

            if not col:
                return jsonify(
                    {
                        "success": False,
                        "error": "Column required for histogram",
                    }
                ), 400

            chart_json = create_histogram(
                df,
                col,
                title=title,
            )

            if not chart_title:
                chart_title = f"Histogram: {col}"

        elif chart_type == "scatter":
            if not x_column or not y_column:
                return jsonify(
                    {
                        "success": False,
                        "error": "X and Y columns required",
                    }
                ), 400

            chart_json = create_scatter_plot(
                df,
                x_column,
                y_column,
                color_column,
                None,
                title,
            )

            if not chart_title:
                chart_title = f"Scatter: {x_column} vs {y_column}"

        elif chart_type == "box":
            col = x_column or column

            if not col:
                return jsonify(
                    {
                        "success": False,
                        "error": "Column required for box plot",
                    }
                ), 400

            chart_json = create_box_plot(
                df,
                col,
                y_column,
                title,
            )

            if not chart_title:
                chart_title = f"Box Plot: {col}"

        elif chart_type == "violin":
            col = x_column or column

            if not col:
                return jsonify(
                    {
                        "success": False,
                        "error": "Column required for violin plot",
                    }
                ), 400

            chart_json = create_violin_plot(
                df,
                col,
                y_column,
                title,
            )

            if not chart_title:
                chart_title = f"Violin Plot: {col}"

        elif chart_type == "heatmap":
            chart_json = create_heatmap(df, title)

            if not chart_title:
                chart_title = "Correlation Heatmap"

        elif chart_type == "area":
            if not x_column or not y_column:
                return jsonify(
                    {
                        "success": False,
                        "error": "X and Y columns required",
                    }
                ), 400

            chart_json = create_area_chart(
                df,
                x_column,
                [y_column],
                title,
            )

            if not chart_title:
                chart_title = f"Area Chart: {x_column}"

        elif chart_type == "bubble":
            if not x_column or not y_column or not size_column:
                return jsonify(
                    {
                        "success": False,
                        "error": "X, Y, and Size columns required",
                    }
                ), 400

            chart_json = create_bubble_chart(
                df,
                x_column,
                y_column,
                size_column,
                color_column,
                title,
            )

            if not chart_title:
                chart_title = f"Bubble Chart: {x_column} vs {y_column}"

        else:
            return jsonify(
                {
                    "success": False,
                    "error": f"Unsupported chart type: {chart_type}",
                }
            ), 400

        if not chart_json:
            return jsonify(
                {
                    "success": False,
                    "error": "Chart creation failed",
                }
            ), 500

        return jsonify(
            {
                "success": True,
                "chart": chart_json,
                "title": chart_title,
                "chart_type": chart_type,
            }
        )

    except Exception as e:
        logger.exception("Chart creation error: %s", e)

        return jsonify(
            {
                "success": False,
                "error": str(e),
            }
        ), 500


@app.route("/api/suggest_charts")
def api_suggest_charts():
    if "current_file" not in session:
        return jsonify(
            {
                "success": False,
                "error": "No file uploaded",
            }
        ), 400

    try:
        filepath = session["current_file"]["filepath"]
        df = load_dataframe(filepath)

        from analysis.charts import suggest_charts # type: ignore

        suggestions = suggest_charts(df)

        return jsonify(
            {
                "success": True,
                "suggestions": suggestions,
            }
        )

    except Exception as e:
        logger.exception("Suggest charts error: %s", e)

        return jsonify(
            {
                "success": False,
                "error": str(e),
            }
        ), 500


# ============================================================
# API - SAVE ANALYSIS RESULT
# ============================================================

@app.route("/api/save_analysis", methods=["POST"])
def api_save_analysis():
    """Save cleaning/statistics/chart/insight results to MySQL."""
    if "user_id" not in session:
        return jsonify(
            {
                "success": False,
                "error": "Login required",
            }
        ), 401

    try:
        data = get_json_data()

        analysis_type = str(
            data.get("analysis_type", "analysis")
        ).strip()

        result_data = data.get("result_data", {})

        upload_id = (
            data.get("upload_id")
            or session.get("current_file", {}).get("upload_id")
        )

        if not upload_id:
            return jsonify(
                {
                    "success": False,
                    "error": "No upload_id available",
                }
            ), 400

        db = SessionLocal()

        try:
            record = AnalysisResult(
                user_id=int(session["user_id"]),
                upload_id=int(upload_id),
                analysis_type=analysis_type,
                result_data=result_data,
                created_at=datetime.utcnow(),
            )

            db.add(record)
            db.commit()
            db.refresh(record)

            return jsonify(
                {
                    "success": True,
                    "message": "Analysis saved successfully",
                    "analysis_id": record.id,
                }
            ), 201

        except Exception:
            db.rollback()
            raise

        finally:
            db.close()

    except Exception as e:
        logger.exception("Save analysis error: %s", e)

        return jsonify(
            {
                "success": False,
                "error": str(e),
            }
        ), 500


# ============================================================
# HEALTH CHECK
# ============================================================

@app.route("/api/health")
def health():
    database_ok = False

    try:
        database_ok = bool(test_connection())
    except Exception:
        database_ok = False

    return jsonify(
        {
            "success": True,
            "app": app.config["APP_NAME"],
            "version": app.config["APP_VERSION"],
            "database": "connected" if database_ok else "disconnected",
        }
    )


# ============================================================
# ERROR HANDLERS
# ============================================================

@app.errorhandler(404)
def not_found(error):
    # Return JSON for API requests, normal HTML for pages
    if request.path.startswith("/api/"):
        return jsonify(
            {
                "success": False,
                "error": "API endpoint not found",
                "path": request.path,
            }
        ), 404

    return render_template(
        "404.html",
        app_name=app.config["APP_NAME"],
    ), 404


@app.errorhandler(500)
def internal_error(error):
    if request.path.startswith("/api/"):
        return jsonify(
            {
                "success": False,
                "error": "Internal server error",
            }
        ), 500

    return render_template(
        "500.html",
        app_name=app.config["APP_NAME"],
    ), 500


@app.errorhandler(413)
def too_large(error):
    if request.path.startswith("/api/"):
        return jsonify(
            {
                "success": False,
                "error": "File too large. Maximum size is 50MB.",
            }
        ), 413

    flash("File too large. Maximum size is 50MB.", "error")
    return redirect(url_for("upload"))


# ============================================================
# START APPLICATION
# ============================================================

if __name__ == "__main__":
    initialize_database()

    app.run(
        host="0.0.0.0",
        port=5000,
        debug=app.config["DEBUG"],
    )
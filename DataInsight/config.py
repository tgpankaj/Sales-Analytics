import os
from dotenv import load_dotenv  # type: ignore

load_dotenv()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def _safe_folder(env_name: str, default_name: str) -> str:
    """Return a normalized absolute folder path for local/Render use."""
    value = (os.environ.get(env_name) or default_name).strip()

    # Prefer a project-relative folder for the normal default.
    if not os.path.isabs(value):
        value = os.path.join(BASE_DIR, value)

    return os.path.normpath(value)


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY") or "dev-secret-key-12345"

    UPLOAD_FOLDER = _safe_folder("UPLOAD_FOLDER", "uploads")
    OUTPUT_FOLDER = _safe_folder("OUTPUT_FOLDER", "outputs")
    MAX_CONTENT_LENGTH = int(
        os.environ.get("MAX_CONTENT_LENGTH") or 50 * 1024 * 1024
    )
    ALLOWED_EXTENSIONS = {"csv", "xlsx", "xls"}

    SESSION_TYPE = "filesystem"
    SESSION_PERMANENT = False
    SESSION_COOKIE_SECURE = False
    SESSION_USE_SIGNER = True
    SESSION_FILE_DIR = os.path.join(BASE_DIR, "flask_session")
    SESSION_FILE_THRESHOLD = 500

    DB_HOST = os.environ.get("DB_HOST", "localhost")
    DB_USER = os.environ.get("DB_USER", "root")
    DB_PASSWORD = os.environ.get("DB_PASSWORD", "")
    DB_NAME = os.environ.get("DB_NAME", "datainsight")
    DB_PORT = int(os.environ.get("DB_PORT", 3306))

    APP_NAME = "DataInsight"
    APP_VERSION = "2.0.0"
    DEBUG = os.environ.get("DEBUG", "True").lower() == "true"

    @staticmethod
    def init_app(app):
        pass


class DevelopmentConfig(Config):
    DEBUG = True


class ProductionConfig(Config):
    DEBUG = False
    SESSION_COOKIE_SECURE = True


config = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "default": DevelopmentConfig,
}
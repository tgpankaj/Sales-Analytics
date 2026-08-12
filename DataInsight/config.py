import os
from dotenv import load_dotenv # type: ignore

load_dotenv()


class Config:
    # Flask config
    SECRET_KEY = os.environ.get("SECRET_KEY") or "dev-secret-key-12345"

    # File upload config
    UPLOAD_FOLDER = os.environ.get("UPLOAD_FOLDER") or "uploads/"
    OUTPUT_FOLDER = os.environ.get("OUTPUT_FOLDER") or "outputs/"
    MAX_CONTENT_LENGTH = int(
        os.environ.get("MAX_CONTENT_LENGTH") or 50 * 1024 * 1024
    )
    ALLOWED_EXTENSIONS = {"csv", "xlsx", "xls"}

    # Session config
    SESSION_TYPE = "filesystem"
    SESSION_PERMANENT = False
    SESSION_COOKIE_SECURE = False
    SESSION_USE_SIGNER = True
    SESSION_FILE_DIR = "./flask_session/"
    SESSION_FILE_THRESHOLD = 500

    # MySQL Database config
    DB_HOST = os.environ.get("DB_HOST", "localhost")
    DB_USER = os.environ.get("DB_USER", "root")
    DB_PASSWORD = os.environ.get("DB_PASSWORD", "")
    DB_NAME = os.environ.get("DB_NAME", "datainsight")
    DB_PORT = int(os.environ.get("DB_PORT", 3306))

    # App config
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
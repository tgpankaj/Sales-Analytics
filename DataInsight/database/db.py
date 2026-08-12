"""
Database Module - MySQL Connection
"""

import os
import logging
import pymysql # type: ignore

from dotenv import load_dotenv # type: ignore
from sqlalchemy import create_engine # type: ignore
from sqlalchemy.orm import sessionmaker, declarative_base # type: ignore

# Load .env
load_dotenv()

logger = logging.getLogger(__name__)


# ========================================
# Database Configuration
# ========================================

DB_HOST = os.environ.get("DB_HOST", "localhost")
DB_USER = os.environ.get("DB_USER", "root")
DB_PASSWORD = os.environ.get("DB_PASSWORD", "")
DB_NAME = os.environ.get("DB_NAME", "datainsight")
DB_PORT = int(os.environ.get("DB_PORT", 3306))


# ========================================
# Database URL
# ========================================

DATABASE_URL = (
    f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}"
    f"@{DB_HOST}:{DB_PORT}/{DB_NAME}"
)


# ========================================
# Create SQLAlchemy Engine
# ========================================

try:
    engine = create_engine(
        DATABASE_URL,
        echo=False,
        pool_pre_ping=True,
        pool_recycle=3600
    )

    # Test SQLAlchemy connection
    with engine.connect() as connection:
        print("✅ SQLAlchemy database connection successful!")

except Exception as e:
    print(f"❌ Database connection failed: {e}")
    engine = None


# ========================================
# Session Factory
# ========================================

SessionLocal = (
    sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine
    )
    if engine
    else None
)


# ========================================
# Base Model
# ========================================

Base = declarative_base()


# ========================================
# Get Database Session
# ========================================

def get_db():
    """Get database session"""

    if SessionLocal is None:
        raise Exception("Database is not connected")

    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()


# ========================================
# Initialize Database Tables
# ========================================

def init_db():
    """Create all database tables"""

    if engine is None:
        print("❌ Cannot initialize database: No database engine")
        return False

    try:
        # Import models to register them with Base
        from database.models import User, UploadHistory, AnalysisResult

        Base.metadata.create_all(bind=engine)

        print("✅ Database tables created successfully!")
        return True

    except Exception as e:
        print(f"❌ Database initialization error: {e}")
        return False


# ========================================
# Test MySQL Connection
# ========================================

def test_connection():
    """Test direct MySQL connection"""

    try:
        connection = pymysql.connect(
            host=DB_HOST,
            user=DB_USER,
            password=DB_PASSWORD,
            database=DB_NAME,
            port=DB_PORT
        )

        connection.close()

        print("✅ MySQL connection test successful!")
        return True

    except Exception as e:
        print(f"❌ MySQL connection test failed: {e}")
        return False
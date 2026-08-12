"""
Database Models - SQLAlchemy ORM
"""

from datetime import datetime
import enum

from sqlalchemy import ( # type: ignore
    Column,
    Integer,
    String,
    DateTime,
    ForeignKey,
    JSON,
    Enum
)
from sqlalchemy.orm import relationship # type: ignore

from database.db import Base


# ========================================
# User Model
# ========================================

class User(Base):
    """User model"""

    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(100), unique=True, nullable=False, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(200))

    created_at = Column(DateTime, default=datetime.utcnow)
    last_login = Column(DateTime)

    is_active = Column(Integer, default=1)
    is_admin = Column(Integer, default=0)

    # Relationships
    uploads = relationship(
        "UploadHistory",
        back_populates="user"
    )

    analyses = relationship(
        "AnalysisResult",
        back_populates="user"
    )

    def to_dict(self):
        return {
            "id": self.id,
            "username": self.username,
            "email": self.email,
            "full_name": self.full_name,
            "created_at": (
                self.created_at.isoformat()
                if self.created_at else None
            ),
            "last_login": (
                self.last_login.isoformat()
                if self.last_login else None
            ),
            "is_active": bool(self.is_active),
            "is_admin": bool(self.is_admin)
        }


# ========================================
# Upload History Model
# ========================================

class UploadHistory(Base):
    """Upload history model"""

    __tablename__ = "upload_history"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    filename = Column(String(255), nullable=False)
    original_filename = Column(String(255))

    file_size = Column(Integer)

    file_type = Column(String(50))

    rows_count = Column(Integer)
    columns_count = Column(Integer)

    filepath = Column(String(500))

    status = Column(
        Enum(
            "uploaded",
            "processing",
            "completed",
            "failed",
            name="status_enum"
        ),
        default="uploaded"
    )

    uploaded_at = Column(
        DateTime,
        default=datetime.utcnow
    )

    processed_at = Column(DateTime)

    # Relationships
    user = relationship(
        "User",
        back_populates="uploads"
    )

    analyses = relationship(
        "AnalysisResult",
        back_populates="upload"
    )

    def to_dict(self):
        return {
            "id": self.id,
            "filename": self.filename,
            "original_filename": self.original_filename,
            "file_size": self.file_size,
            "file_size_mb": (
                round(
                    self.file_size / 1024 / 1024,
                    2
                )
                if self.file_size else 0
            ),
            "file_type": self.file_type,
            "rows_count": self.rows_count,
            "columns_count": self.columns_count,
            "status": self.status,
            "uploaded_at": (
                self.uploaded_at.isoformat()
                if self.uploaded_at else None
            ),
            "processed_at": (
                self.processed_at.isoformat()
                if self.processed_at else None
            )
        }


# ========================================
# Analysis Result Model
# ========================================

class AnalysisResult(Base):
    """Analysis results model"""

    __tablename__ = "analysis_results"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    upload_id = Column(
        Integer,
        ForeignKey("upload_history.id"),
        nullable=False
    )

    analysis_type = Column(String(100))

    result_data = Column(JSON)

    created_at = Column(
        DateTime,
        default=datetime.utcnow
    )

    # Relationships
    user = relationship(
        "User",
        back_populates="analyses"
    )

    upload = relationship(
        "UploadHistory",
        back_populates="analyses"
    )

    def to_dict(self):
        return {
            "id": self.id,
            "analysis_type": self.analysis_type,
            "result_data": self.result_data,
            "created_at": (
                self.created_at.isoformat()
                if self.created_at else None
            )
        }


# ========================================
# Create Tables
# ========================================

def create_tables():
    """Create all database tables"""

    from database.db import engine

    if engine is None:
        print("❌ Database engine is not available")
        return False

    try:
        Base.metadata.create_all(bind=engine)
        print("✅ All database tables created successfully!")
        return True

    except Exception as e:
        print(f"❌ Error creating tables: {e}")
        return False
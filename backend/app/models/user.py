from sqlalchemy import Column, Integer, String, DateTime, Enum, Boolean
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
from app.database import Base


class UserRole(str, enum.Enum):
    ADMIN = "admin"
    SECURITY = "security"
    DEVELOPER = "developer"


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=True)
    password = Column(String(200), nullable=False)
    role = Column(String(20), default=UserRole.DEVELOPER.value)
    department = Column(String(100))
    first_login = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    assets = relationship("Asset", back_populates="owner", foreign_keys="Asset.owner_id")
    discovered_vulnerabilities = relationship("Vulnerability", back_populates="discoverer", foreign_keys="Vulnerability.discoverer_id")
    assigned_vulnerabilities = relationship("Vulnerability", back_populates="assignee", foreign_keys="Vulnerability.assignee_id")
    knowledge_articles = relationship("Knowledge", back_populates="author")
    notifications = relationship("Notification", back_populates="user", cascade="all, delete-orphan")

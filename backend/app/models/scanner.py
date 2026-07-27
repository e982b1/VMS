from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, ForeignKey, JSON
from sqlalchemy.orm import relationship
import enum
from datetime import datetime
from app.database import Base


class ScannerStatus(str, enum.Enum):
    ONLINE = "online"
    OFFLINE = "offline"
    ERROR = "error"


class ScannerType(str, enum.Enum):
    RSAS = "rsas"  # 绿盟远程安全评估系统
    HIDS = "hids"  # 青藤云 HIDS 系统


class Scanner(Base):
    __tablename__ = "scanners"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False, index=True)
    scanner_type = Column(String(50), default=ScannerType.RSAS.value, nullable=False)
    ip_address = Column(String(50), nullable=False, index=True)
    port = Column(Integer, default=443, nullable=False)
    username = Column(String(100), nullable=False)
    password = Column(String(200), nullable=False)
    description = Column(Text)
    status = Column(String(20), default=ScannerStatus.OFFLINE.value, index=True)
    last_checked_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    tasks = relationship("ScannerTask", back_populates="scanner")


class ScannerTask(Base):
    __tablename__ = "scanner_tasks"

    id = Column(Integer, primary_key=True, index=True)
    scanner_id = Column(Integer, ForeignKey("scanners.id"), nullable=False, index=True)
    task_name = Column(String(200), nullable=False)
    scanner_task_id = Column(Integer, nullable=True, index=True)
    task_type = Column(String(50), nullable=False)
    targets = Column(Text, nullable=False)
    template_id = Column(String(100), nullable=True)
    status = Column(String(50), default="pending", index=True)
    progress = Column(Integer, default=0)
    start_time = Column(DateTime, nullable=True)
    end_time = Column(DateTime, nullable=True)
    error_message = Column(Text)
    
    notify_enabled = Column(Boolean, default=True)
    notify_receivers = Column(JSON, default=list)
    notify_channels = Column(JSON, default=lambda: ["email", "dingtalk"])
    vuln_import_status = Column(String(20), default="pending", index=True)
    vuln_import_count = Column(Integer, default=0)
    import_error = Column(Text)
    
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    scanner = relationship("Scanner", back_populates="tasks")
    vulnerabilities = relationship("Vulnerability", back_populates="scanner_task")
    notifications = relationship("Notification", back_populates="scanner_task", cascade="all, delete-orphan")

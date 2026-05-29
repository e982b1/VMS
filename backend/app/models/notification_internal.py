from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, ForeignKey, Enum
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
from app.database import Base


class NotificationType(str, enum.Enum):
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    SUCCESS = "success"


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    
    type = Column(String(20), default=NotificationType.INFO.value, index=True)
    title = Column(String(200), nullable=False)
    content = Column(Text, nullable=False)
    
    user_id = Column(Integer, ForeignKey("users.id"), index=True)
    scanner_task_id = Column(Integer, ForeignKey("scanner_tasks.id"), nullable=True, index=True)
    
    is_read = Column(Boolean, default=False, index=True)
    read_at = Column(DateTime, nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    
    # 使用字符串延迟引用，避免循环导入
    user = relationship("User", back_populates="notifications")
    scanner_task = relationship("ScannerTask", back_populates="notifications")

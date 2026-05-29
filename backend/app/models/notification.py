from sqlalchemy import Column, Integer, String, Boolean, DateTime, JSON
from datetime import datetime
from app.database import Base


class NotificationConfig(Base):
    __tablename__ = "notification_configs"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, index=True, nullable=False)
    
    smtp_enabled = Column(Boolean, default=False)
    smtp_host = Column(String(255))
    smtp_port = Column(Integer, default=587)
    smtp_user = Column(String(100))
    smtp_password = Column(String(255))
    smtp_from = Column(String(100))
    
    dingtalk_enabled = Column(Boolean, default=False)
    dingtalk_webhook = Column(String(500))
    dingtalk_secret = Column(String(100))
    
    default_receivers = Column(JSON, default=list)
    default_dingtalk_receivers = Column(JSON, default=list)
    
    is_default = Column(Boolean, default=False, index=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base


class Asset(Base):
    __tablename__ = "assets"

    id = Column(Integer, primary_key=True, index=True)
    ip = Column(String(50), index=True)
    os = Column(String(100))
    db_type = Column(String(50))
    url = Column(String(500))
    owner_id = Column(Integer, ForeignKey("users.id"))
    department = Column(String(100), index=True)
    app_system = Column(String(100), index=True)
    tech_stack = Column(String(200))
    port_service = Column(Text)
    system_type = Column(String(50), default="internal", index=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    owner = relationship("User", back_populates="assets")
    vulnerabilities = relationship("Vulnerability", back_populates="asset")
    related_vulnerabilities = relationship("Vulnerability", secondary="vulnerability_assets", back_populates="assets")
    history_records = relationship("AssetHistory", back_populates="asset")

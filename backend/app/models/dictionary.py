from sqlalchemy import Column, Integer, String, Text, DateTime, UniqueConstraint
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
from app.database import Base


class DictCategory(str, enum.Enum):
    DEPARTMENT = "department"
    VULN_SOURCE = "vuln_source"
    VULN_TYPE = "vuln_type"
    VULN_LEVEL = "vuln_level"
    VULN_STATUS = "vuln_status"
    TECH_STACK = "tech_stack"
    OS_TYPE = "os_type"
    DB_TYPE = "db_type"


class DataDictionary(Base):
    __tablename__ = "data_dictionaries"

    id = Column(Integer, primary_key=True, index=True)
    category = Column(String(50), index=True, nullable=False)
    name = Column(String(100), nullable=False)
    code = Column(String(50), index=True)
    description = Column(Text)
    sort_order = Column(Integer, default=0)
    is_active = Column(Integer, default=1)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    __table_args__ = (
        UniqueConstraint('category', 'name', name='unique_category_name'),
    )

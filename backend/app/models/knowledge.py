from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base


class Knowledge(Base):
    __tablename__ = "knowledge"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False, index=True)
    content = Column(Text)
    category_id = Column(Integer, ForeignKey("knowledge_categories.id"), index=True)
    author_id = Column(Integer, ForeignKey("users.id"))
    related_types = Column(String(200))
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    source_vulnerability_id = Column(Integer, ForeignKey("vulnerabilities.id"), nullable=True, index=True)

    category = relationship("KnowledgeCategory", back_populates="articles")
    author = relationship("User", back_populates="knowledge_articles")
    source_vulnerability = relationship("Vulnerability", backref="related_knowledge")


class KnowledgeCategory(Base):
    __tablename__ = "knowledge_categories"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False, index=True)
    parent_id = Column(Integer, ForeignKey("knowledge_categories.id"), nullable=True)
    level = Column(Integer, default=1)
    created_at = Column(DateTime, default=datetime.utcnow)

    parent = relationship("KnowledgeCategory", remote_side=[id], backref="children")
    articles = relationship("Knowledge", back_populates="category")

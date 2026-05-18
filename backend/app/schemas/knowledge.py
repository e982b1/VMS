from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class KnowledgeCategoryBase(BaseModel):
    name: str
    parent_id: Optional[int] = None


class KnowledgeCategoryCreate(KnowledgeCategoryBase):
    pass


class KnowledgeCategoryUpdate(BaseModel):
    name: Optional[str] = None
    parent_id: Optional[int] = None


class KnowledgeCategoryResponse(KnowledgeCategoryBase):
    id: int
    level: int
    created_at: datetime

    class Config:
        from_attributes = True


class KnowledgeBase(BaseModel):
    title: str
    content: Optional[str] = None
    category_id: Optional[int] = None
    related_types: Optional[str] = None


class KnowledgeCreate(KnowledgeBase):
    pass


class KnowledgeUpdate(BaseModel):
    title: Optional[str] = None
    content: Optional[str] = None
    category_id: Optional[int] = None
    related_types: Optional[str] = None


class KnowledgeAttachment(BaseModel):
    filename: str
    file_type: Optional[str] = None
    file_size: Optional[int] = None


class KnowledgeResponse(KnowledgeBase):
    id: int
    author_id: Optional[int] = None
    created_at: datetime
    updated_at: datetime
    category: Optional[KnowledgeCategoryResponse] = None
    attachments: List[KnowledgeAttachment] = []

    class Config:
        from_attributes = True


class KnowledgeBrief(BaseModel):
    id: int
    title: str
    category_id: Optional[int] = None

    class Config:
        from_attributes = True


class KnowledgeListResponse(BaseModel):
    total: int
    items: List[KnowledgeResponse]


class KnowledgeSearchResponse(BaseModel):
    total: int
    items: List[KnowledgeResponse]
    query: str

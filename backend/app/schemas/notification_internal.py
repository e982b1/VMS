from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from enum import Enum


class NotificationType(str, Enum):
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    SUCCESS = "success"


class NotificationBase(BaseModel):
    type: str = Field(default="info", description="通知类型")
    title: str = Field(..., description="通知标题")
    content: str = Field(..., description="通知内容")


class NotificationCreate(NotificationBase):
    user_id: Optional[int] = None
    scanner_task_id: Optional[int] = None


class NotificationResponse(NotificationBase):
    id: int
    user_id: Optional[int] = None
    scanner_task_id: Optional[int] = None
    is_read: bool
    read_at: Optional[datetime] = None
    created_at: datetime

    class Config:
        from_attributes = True


class NotificationUpdate(BaseModel):
    is_read: Optional[bool] = None


class NotificationListResponse(BaseModel):
    total: int
    items: List[NotificationResponse]

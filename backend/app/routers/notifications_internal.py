from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
from app.database import get_db
from app.models.user import User
from app.models.notification_internal import Notification, NotificationType
from app.schemas.notification_internal import (
    NotificationResponse,
    NotificationCreate,
    NotificationListResponse
)
from app.utils.security import get_current_user

router = APIRouter(prefix="/api/notifications", tags=["站内通知"])


@router.get("/internal", response_model=NotificationListResponse)
async def list_notifications(
    page: int = 1,
    limit: int = 20,
    unread_only: bool = False,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取当前用户的站内通知列表"""
    query = db.query(Notification).filter(Notification.user_id == current_user.id)
    
    if unread_only:
        query = query.filter(Notification.is_read == False)
    
    query = query.order_by(Notification.created_at.desc())
    
    total = query.count()
    notifications = query.offset((page - 1) * limit).limit(limit).all()
    
    return NotificationListResponse(
        total=total,
        items=[NotificationResponse.model_validate(n) for n in notifications]
    )


@router.get("/internal/count")
async def count_unread_notifications(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取未读通知数量"""
    count = db.query(Notification).filter(
        Notification.user_id == current_user.id,
        Notification.is_read == False
    ).count()
    return {"unread_count": count}


@router.post("/internal/mark-as-read")
async def mark_as_read(
    notification_ids: List[int],
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """批量标记通知为已读"""
    db.query(Notification).filter(
        Notification.id.in_(notification_ids),
        Notification.user_id == current_user.id
    ).update({
        "is_read": True,
        "read_at": datetime.utcnow()
    })
    db.commit()
    return {"message": "已标记为已读"}


@router.post("/internal/mark-all-as-read")
async def mark_all_as_read(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """全部标记为已读"""
    db.query(Notification).filter(
        Notification.user_id == current_user.id,
        Notification.is_read == False
    ).update({
        "is_read": True,
        "read_at": datetime.utcnow()
    })
    db.commit()
    return {"message": "已全部标记为已读"}


@router.delete("/internal/{notification_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_notification(
    notification_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """删除通知"""
    notification = db.query(Notification).filter(
        Notification.id == notification_id,
        Notification.user_id == current_user.id
    ).first()
    if not notification:
        raise HTTPException(status_code=404, detail="通知不存在")
    
    db.delete(notification)
    db.commit()


@router.delete("/internal/clear", status_code=status.HTTP_204_NO_CONTENT)
async def clear_notifications(
    notification_type: Optional[str] = None,
    older_than_days: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """清空通知"""
    query = db.query(Notification).filter(
        Notification.user_id == current_user.id,
        Notification.is_read == True
    )
    
    if notification_type:
        query = query.filter(Notification.type == notification_type)
    
    if older_than_days:
        from datetime import timedelta
        cutoff_time = datetime.utcnow() - timedelta(days=older_than_days)
        query = query.filter(Notification.created_at < cutoff_time)
    
    count = query.count()
    query.delete(synchronize_session=False)
    db.commit()
    
    return {"message": f"已删除 {count} 条通知"}


# 后台任务使用的通知创建函数
def create_notification(
    db: Session,
    user_id: int,
    title: str,
    content: str,
    notification_type: str = "info",
    scanner_task_id: Optional[int] = None
):
    """
    创建系统内通知
    
    用于后台任务和服务中
    """
    notification = Notification(
        user_id=user_id,
        type=notification_type,
        title=title,
        content=content,
        scanner_task_id=scanner_task_id
    )
    
    try:
        db.add(notification)
        db.commit()
        return notification
    except Exception as e:
        db.rollback()
        return None

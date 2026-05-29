from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from app.database import get_db
from app.models.user import User, UserRole
from app.models.notification import NotificationConfig
from app.schemas.notification import (
    NotificationConfigResponse,
    NotificationConfigUpdate,
    EmailTestRequest,
    DingTalkTestRequest
)
from app.utils.security import get_current_user, require_roles
from app.services.notification_service import notification_service

router = APIRouter(prefix="/api/notifications", tags=["通知配置"])


@router.get("/config", response_model=NotificationConfigResponse)
async def get_notification_config(
    config_id: int = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取通知配置"""
    query = db.query(NotificationConfig)
    
    if config_id:
        config = query.filter(NotificationConfig.id == config_id).first()
        if not config:
            raise HTTPException(status_code=404, detail="配置不存在")
    else:
        config = query.filter(NotificationConfig.is_default == True).first()
        if not config:
            configs = query.all()
            config = configs[0] if configs else None
        
        if not config:
            raise HTTPException(status_code=404, detail="未配置通知")
    
    return NotificationConfigResponse.model_validate(config)


@router.put("/config", response_model=NotificationConfigResponse)
async def update_notification_config(
    config_data: NotificationConfigUpdate,
    config_id: int = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN.value]))
):
    """更新通知配置"""
    query = db.query(NotificationConfig)
    
    if config_id:
        config = query.filter(NotificationConfig.id == config_id).first()
        if not config:
            raise HTTPException(status_code=404, detail="配置不存在")
    else:
        config = query.filter(NotificationConfig.is_default == True).first()
        if not config:
            config = NotificationConfig(name="默认配置", is_default=True)
            db.add(config)
    
    update_data = config_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        if value is not None:
            setattr(config, field, value)
    
    if update_data.get("is_default"):
        db.query(NotificationConfig).update({NotificationConfig.is_default: False})
        config.is_default = True
    
    db.commit()
    db.refresh(config)
    
    return NotificationConfigResponse.model_validate(config)


@router.post("/test-email")
async def test_email(
    request: EmailTestRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN.value]))
):
    """测试邮件发送"""
    config = db.query(NotificationConfig).filter(NotificationConfig.is_default == True).first()
    if not config or not config.smtp_enabled:
        raise HTTPException(status_code=400, detail="邮件通知未启用")
    
    success = await notification_service.send_email(
        to=[request.to],
        subject=request.subject,
        content=request.content,
        smtp_host=config.smtp_host,
        smtp_port=config.smtp_port,
        smtp_user=config.smtp_user,
        smtp_password=config.smtp_password,
        smtp_from=config.smtp_from,
        use_html=False
    )
    
    if success:
        return {"message": "邮件发送成功"}
    else:
        raise HTTPException(status_code=500, detail="邮件发送失败")


@router.post("/test-dingtalk")
async def test_dingtalk(
    request: DingTalkTestRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN.value]))
):
    """测试钉钉发送"""
    config = db.query(NotificationConfig).filter(NotificationConfig.is_default == True).first()
    if not config or not config.dingtalk_enabled:
        raise HTTPException(status_code=400, detail="钉钉通知未启用")
    
    content = {
        "msgtype": request.msgtype,
        "text" if request.msgtype == "text" else "markdown": {
            "content" if request.msgtype == "text" else "text": request.content
        }
    }
    
    success = await notification_service.send_dingtalk(
        webhook_url=config.dingtalk_webhook,
        content=content,
        secret=config.dingtalk_secret
    )
    
    if success:
        return {"message": "钉钉消息发送成功"}
    else:
        raise HTTPException(status_code=500, detail="钉钉消息发送失败")

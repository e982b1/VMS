from pydantic import BaseModel, Field, HttpUrl, validator
from typing import Optional, List
from datetime import datetime

from app.schemas.scanner import ScannerTaskBase


class NotificationConfigBase(BaseModel):
    name: str = Field(..., description="配置名称")
    
    smtp_enabled: bool = Field(default=False, description="是否启用邮件通知")
    smtp_host: Optional[str] = Field(None, description="SMTP 服务器地址")
    smtp_port: int = Field(default=587, ge=1, le=65535, description="SMTP 端口")
    smtp_user: Optional[str] = Field(None, description="SMTP 用户名")
    smtp_password: Optional[str] = Field(None, description="SMTP 密码")
    smtp_from: Optional[str] = Field(None, description="发件人邮箱地址")
    
    dingtalk_enabled: bool = Field(default=False, description="是否启用钉钉通知")
    dingtalk_webhook: Optional[str] = Field(None, description="钉钉 Webhook 地址")
    dingtalk_secret: Optional[str] = Field(None, description="钉钉加签密钥")
    
    default_receivers: List[str] = Field(default_factory=list, description="默认邮件接收人列表")
    default_dingtalk_receivers: List[str] = Field(default_factory=list, description="默认钉钉接收人列表")
    
    is_default: bool = Field(default=False, description="是否为默认配置")


class NotificationConfigCreate(NotificationConfigBase):
    pass


class NotificationConfigUpdate(BaseModel):
    name: Optional[str] = None
    smtp_enabled: Optional[bool] = None
    smtp_host: Optional[str] = None
    smtp_port: Optional[int] = None
    smtp_user: Optional[str] = None
    smtp_password: Optional[str] = None
    smtp_from: Optional[str] = None
    dingtalk_enabled: Optional[bool] = None
    dingtalk_webhook: Optional[str] = None
    dingtalk_secret: Optional[str] = None
    default_receivers: Optional[List[str]] = None
    default_dingtalk_receivers: Optional[List[str]] = None
    is_default: Optional[bool] = None


class NotificationConfigResponse(NotificationConfigBase):
    id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class EmailTestRequest(BaseModel):
    to: str = Field(..., description="接收人邮箱")
    subject: str = Field(..., description="邮件主题")
    content: str = Field(..., description="邮件内容")


class DingTalkTestRequest(BaseModel):
    content: str = Field(..., description="消息内容")
    msgtype: str = Field(default="text", description="消息类型：text, markdown")


class ScannerTaskCreateWithNotify(ScannerTaskBase):
    scanner_id: int
    notify_enabled: bool = Field(default=True, description="是否启用通知")
    notify_receivers: List[str] = Field(default_factory=list, description="通知接收人列表")
    notify_channels: List[str] = Field(default_factory=lambda: ["email", "dingtalk"], description="通知渠道")
    auto_import_vulns: bool = Field(default=True, description="是否自动导入漏洞")


class ScannerTaskWithNotify(ScannerTaskBase):
    id: int
    scanner_id: int
    scanner_task_id: Optional[int] = None
    status: str
    progress: int
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    error_message: Optional[str] = None
    notify_enabled: bool
    notify_receivers: List[str]
    notify_channels: List[str]
    vuln_import_status: str
    vuln_import_count: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

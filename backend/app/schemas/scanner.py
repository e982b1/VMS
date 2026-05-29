from pydantic import BaseModel, Field, HttpUrl
from typing import Optional, List
from datetime import datetime
from enum import Enum


class ScannerTypeEnum(str, Enum):
    RSAS = "rsas"


class ScannerStatusEnum(str, Enum):
    ONLINE = "online"
    OFFLINE = "offline"
    ERROR = "error"


class ScannerBase(BaseModel):
    name: str = Field(..., description="扫描器名称")
    scanner_type: ScannerTypeEnum = Field(default=ScannerTypeEnum.RSAS, description="扫描器类型")
    ip_address: str = Field(..., description="扫描器 IP 地址")
    port: int = Field(default=443, ge=1, le=65535, description="扫描器端口")
    username: str = Field(..., description="登录用户名")
    password: str = Field(..., description="登录密码")
    description: Optional[str] = Field(None, description="描述信息")


class ScannerCreate(ScannerBase):
    """创建扫描器请求"""
    pass


class ScannerUpdate(BaseModel):
    """更新扫描器请求"""
    name: Optional[str] = None
    ip_address: Optional[str] = None
    port: Optional[int] = None
    username: Optional[str] = None
    password: Optional[str] = None
    description: Optional[str] = None
    status: Optional[ScannerStatusEnum] = None


class ScannerResponse(ScannerBase):
    """扫描器响应"""
    id: int
    status: str
    last_checked_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ScannerListResponse(BaseModel):
    """扫描器列表响应"""
    total: int
    items: List[ScannerResponse]


class ScannerTestConnectionRequest(BaseModel):
    """测试连接请求"""
    ip_address: str
    port: int = 443
    username: str
    password: str


class ScannerTestConnectionResponse(BaseModel):
    """测试连接响应"""
    success: bool
    message: str
    scanner_info: Optional[dict] = None


class ScannerTaskStatusEnum(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    PAUSED = "paused"


class ScannerTaskBase(BaseModel):
    task_name: str = Field(..., description="任务名称")
    task_type: str = Field(..., description="任务类型：vul, baseline, pwd, web 等")
    targets: str = Field(..., description="扫描目标")
    template_id: Optional[str] = Field(None, description="模板 ID")


class ScannerTaskCreate(ScannerTaskBase):
    """创建扫描任务请求"""
    scanner_id: int = Field(..., description="扫描器 ID")


class ScannerTaskUpdate(BaseModel):
    """更新扫描任务请求"""
    status: Optional[str] = None
    progress: Optional[int] = None
    error_message: Optional[str] = None


class ScannerTaskResponse(ScannerTaskBase):
    """扫描任务响应"""
    id: int
    scanner_id: int
    scanner_task_id: Optional[int] = None
    status: str
    progress: int
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    error_message: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ScannerTaskListResponse(BaseModel):
    """扫描任务列表响应"""
    total: int
    items: List[ScannerTaskResponse]

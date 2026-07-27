from pydantic import BaseModel
from typing import Optional, Dict, Any, List, Generic, TypeVar
from datetime import datetime
from app.schemas.user import UserBrief


class AssetBase(BaseModel):
    ip: Optional[str] = None
    os: Optional[str] = None
    db_type: Optional[str] = None
    url: Optional[str] = None
    owner_id: Optional[int] = None
    department: Optional[str] = None
    app_system: Optional[str] = None
    tech_stack: Optional[str] = None
    port_service: Optional[str] = None
    system_type: Optional[str] = "internal"


class AssetCreate(AssetBase):
    pass


class AssetUpdate(AssetBase):
    pass


class AssetResponse(AssetBase):
    id: int
    created_at: datetime
    updated_at: datetime
    owner: Optional[UserBrief] = None
    vuln_stats: Optional[Dict[str, Any]] = None

    class Config:
        orm_mode = True


class AssetBrief(BaseModel):
    id: int
    ip: Optional[str] = None
    app_system: Optional[str] = None

    class Config:
        orm_mode = True


class AssetHistoryResponse(BaseModel):
    id: int
    field_name: str
    old_value: Optional[str] = None
    new_value: Optional[str] = None
    operator_id: Optional[int] = None
    created_at: datetime

    class Config:
        orm_mode = True


class AssetStatistics(BaseModel):
    total: int
    critical_count: int
    high_count: int
    medium_count: int
    low_count: int
    info_count: int
    open_count: int
    closed_count: int


class SystemResponse(BaseModel):
    id: int
    app_system: str
    department: Optional[str] = None
    owner_id: Optional[int] = None
    owner: Optional[UserBrief] = None
    tech_stack: Optional[str] = None
    system_type: Optional[str] = None
    total_assets: int = 0
    total_vulns: int = 0
    critical_vulns: int = 0
    high_vulns: int = 0
    medium_vulns: int = 0
    low_vulns: int = 0
    info_vulns: int = 0

    class Config:
        orm_mode = True


class SystemAssetResponse(AssetBase):
    id: int
    created_at: datetime
    updated_at: datetime
    owner: Optional[UserBrief] = None
    vuln_stats: Optional[Dict[str, Any]] = None

    class Config:
        orm_mode = True


class PaginatedAssetResponse(BaseModel):
    items: List[AssetResponse]
    total: int


class PaginatedSystemResponse(BaseModel):
    items: List[SystemResponse]
    total: int

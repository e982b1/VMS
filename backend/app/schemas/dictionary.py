from pydantic import BaseModel, Field
from typing import Optional, List, Any
from datetime import datetime


class DataDictionaryBase(BaseModel):
    category: str = Field(..., description="字典类别")
    name: str = Field(..., description="字典名称")
    code: Optional[str] = Field(None, description="字典编码")
    description: Optional[str] = Field(None, description="描述")
    sort_order: int = Field(default=0, description="排序")
    is_active: int = Field(default=1, description="是否启用")


class DataDictionaryCreate(DataDictionaryBase):
    pass


class DataDictionaryUpdate(BaseModel):
    category: Optional[str] = None
    name: Optional[str] = None
    code: Optional[str] = None
    description: Optional[str] = None
    sort_order: Optional[int] = None
    is_active: Optional[int] = None


class DataDictionaryResponse(DataDictionaryBase):
    id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class DataDictionaryListResponse(BaseModel):
    total: int
    items: List[DataDictionaryResponse]


class DictCategoryResponse(BaseModel):
    category: str
    name: str
    items: List[DataDictionaryResponse]

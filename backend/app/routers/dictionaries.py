from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import and_
from typing import List, Optional
from app.database import get_db
from app.models.user import User, UserRole
from app.models.dictionary import DataDictionary, DictCategory
from app.schemas.dictionary import (
    DataDictionaryCreate, DataDictionaryUpdate,
    DataDictionaryResponse, DataDictionaryListResponse, DictCategoryResponse
)
from app.utils.security import get_current_user

router = APIRouter(prefix="/api/dictionaries", tags=["数据字典管理"])


@router.get("/", response_model=DataDictionaryListResponse)
async def list_dictionaries(
    page: int = Query(1, ge=1),
    page_size: int = Query(100, ge=1, le=1000),
    category: Optional[str] = None,
    keyword: Optional[str] = None,
    is_active: Optional[bool] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = db.query(DataDictionary)

    if category:
        query = query.filter(DataDictionary.category == category)
    if keyword:
        query = query.filter(DataDictionary.name.contains(keyword))
    if is_active is not None:
        query = query.filter(DataDictionary.is_active == (1 if is_active else 0))

    total = query.count()
    items = query.order_by(DataDictionary.category, DataDictionary.sort_order, DataDictionary.name).offset((page - 1) * page_size).limit(page_size).all()

    return DataDictionaryListResponse(total=total, items=[DataDictionaryResponse.from_orm(item) for item in items])


@router.get("/categories", response_model=List[DictCategoryResponse])
async def list_categories(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    categories = [
        {"category": "department", "name": "部门列表"},
        {"category": "vuln_source", "name": "漏洞来源"},
        {"category": "vuln_type", "name": "漏洞类型"},
        {"category": "vuln_level", "name": "漏洞等级"},
        {"category": "vuln_status", "name": "漏洞状态"},
        {"category": "tech_stack", "name": "技术栈"},
        {"category": "os_type", "name": "操作系统"},
        {"category": "db_type", "name": "数据库类型"},
    ]
    
    result = []
    for cat in categories:
        items = db.query(DataDictionary).filter(
            DataDictionary.category == cat["category"],
            DataDictionary.is_active == 1
        ).order_by(DataDictionary.sort_order, DataDictionary.name).all()
        
        result.append(DictCategoryResponse(
            category=cat["category"],
            name=cat["name"],
            items=[DataDictionaryResponse.from_orm(item) for item in items]
        ))
    
    return result


@router.get("/{dict_id}", response_model=DataDictionaryResponse)
async def get_dictionary(
    dict_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    item = db.query(DataDictionary).filter(DataDictionary.id == dict_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="字典项不存在")
    return DataDictionaryResponse.from_orm(item)


@router.post("/", response_model=DataDictionaryResponse, status_code=status.HTTP_201_CREATED)
async def create_dictionary(
    data: DataDictionaryCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role not in [UserRole.ADMIN.value, UserRole.SECURITY.value]:
        raise HTTPException(status_code=403, detail="没有权限执行此操作")
    
    existing = db.query(DataDictionary).filter(
        DataDictionary.category == data.category,
        DataDictionary.name == data.name
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="该字典项已存在")
    
    db_item = DataDictionary(**data.dict())
    db.add(db_item)
    db.commit()
    db.refresh(db_item)
    return DataDictionaryResponse.from_orm(db_item)


@router.put("/{dict_id}", response_model=DataDictionaryResponse)
async def update_dictionary(
    dict_id: int,
    data: DataDictionaryUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role not in [UserRole.ADMIN.value, UserRole.SECURITY.value]:
        raise HTTPException(status_code=403, detail="没有权限执行此操作")
    
    db_item = db.query(DataDictionary).filter(DataDictionary.id == dict_id).first()
    if not db_item:
        raise HTTPException(status_code=404, detail="字典项不存在")
    
    for key, value in data.dict(exclude_unset=True).items():
        setattr(db_item, key, value)
    
    db.commit()
    db.refresh(db_item)
    return DataDictionaryResponse.from_orm(db_item)


@router.delete("/{dict_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_dictionary(
    dict_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role not in [UserRole.ADMIN.value, UserRole.SECURITY.value]:
        raise HTTPException(status_code=403, detail="没有权限执行此操作")
    
    db_item = db.query(DataDictionary).filter(DataDictionary.id == dict_id).first()
    if not db_item:
        raise HTTPException(status_code=404, detail="字典项不存在")
    
    db.delete(db_item)
    db.commit()
    return None


@router.get("/map/{category}")
async def get_label_map(
    category: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    items = db.query(DataDictionary).filter(
        DataDictionary.category == category,
        DataDictionary.is_active == 1
    ).order_by(DataDictionary.sort_order, DataDictionary.name).all()
    return {item.code: item.name for item in items if item.code}

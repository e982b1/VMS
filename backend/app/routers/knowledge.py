from fastapi import APIRouter, Depends, HTTPException, status, Query, Form
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import or_
from typing import List, Optional
import os
from app.database import get_db
from app.models.user import User, UserRole
from app.models.knowledge import Knowledge, KnowledgeCategory
from app.schemas.knowledge import (
    KnowledgeCreate, KnowledgeUpdate, KnowledgeResponse,
    KnowledgeCategoryCreate, KnowledgeCategoryUpdate, KnowledgeCategoryResponse,
    KnowledgeListResponse, KnowledgeSearchResponse
)
from app.utils.security import get_current_user, require_roles

router = APIRouter(prefix="/api/knowledge", tags=["知识库"])


@router.get("/", response_model=KnowledgeListResponse)
async def list_knowledge(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=1000),
    category_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = db.query(Knowledge).options(joinedload(Knowledge.category))

    if category_id:
        query = query.filter(Knowledge.category_id == category_id)

    total = query.count()
    articles = query.order_by(Knowledge.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()

    return KnowledgeListResponse(total=total, items=[KnowledgeResponse.model_validate(k) for k in articles])


@router.get("/search", response_model=KnowledgeSearchResponse)
async def search_knowledge(
    q: str = Query(..., min_length=1),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = db.query(Knowledge).options(joinedload(Knowledge.category)).filter(
        or_(
            Knowledge.title.contains(q),
            Knowledge.content.contains(q),
            Knowledge.related_types.contains(q)
        )
    )

    total = query.count()
    articles = query.limit(50).all()

    return KnowledgeSearchResponse(total=total, items=[KnowledgeResponse.model_validate(k) for k in articles], query=q)


@router.get("/recommend/{vuln_type}", response_model=List[KnowledgeResponse])
async def recommend_knowledge(
    vuln_type: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    articles = db.query(Knowledge).options(joinedload(Knowledge.category)).filter(
        Knowledge.related_types.contains(vuln_type)
    ).limit(10).all()

    return [KnowledgeResponse.model_validate(k) for k in articles]


@router.get("/categories", response_model=List[KnowledgeCategoryResponse])
async def list_categories(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    categories = db.query(KnowledgeCategory).filter(
        KnowledgeCategory.parent_id == None
    ).all()
    return [KnowledgeCategoryResponse.model_validate(c) for c in categories]


@router.get("/{knowledge_id}", response_model=KnowledgeResponse)
async def get_knowledge(
    knowledge_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    article = db.query(Knowledge).options(
        joinedload(Knowledge.category)
    ).filter(Knowledge.id == knowledge_id).first()

    if not article:
        raise HTTPException(status_code=404, detail="Knowledge not found")
    
    # 扫描附件
    attachment_dir = f"uploads/knowledge/{knowledge_id}"
    attachments = []
    if os.path.exists(attachment_dir):
        for filename in os.listdir(attachment_dir):
            file_path = os.path.join(attachment_dir, filename)
            if os.path.isfile(file_path):
                stat = os.stat(file_path)
                attachments.append({
                    "filename": filename,
                    "file_type": filename.split('.')[-1] if '.' in filename else '',
                    "file_size": stat.st_size
                })
    
    result = KnowledgeResponse.model_validate(article)
    result.attachments = attachments
    return result


@router.post("/", response_model=KnowledgeResponse, status_code=status.HTTP_201_CREATED)
async def create_knowledge(
    knowledge_data: KnowledgeCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN.value, UserRole.SECURITY.value]))
):
    article = Knowledge(
        **knowledge_data.model_dump(exclude_unset=True),
        author_id=current_user.id
    )
    db.add(article)
    db.commit()
    db.refresh(article)
    return KnowledgeResponse.model_validate(article)


@router.put("/{knowledge_id}", response_model=KnowledgeResponse)
async def update_knowledge(
    knowledge_id: int,
    knowledge_data: KnowledgeUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN.value, UserRole.SECURITY.value]))
):
    article = db.query(Knowledge).filter(Knowledge.id == knowledge_id).first()
    if not article:
        raise HTTPException(status_code=404, detail="Knowledge not found")

    update_data = knowledge_data.model_dump(exclude_unset=True)
    for field, new_value in update_data.items():
        setattr(article, field, new_value)

    db.commit()
    db.refresh(article)
    return KnowledgeResponse.model_validate(article)


@router.delete("/{knowledge_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_knowledge(
    knowledge_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN.value]))
):
    article = db.query(Knowledge).filter(Knowledge.id == knowledge_id).first()
    if not article:
        raise HTTPException(status_code=404, detail="Knowledge not found")

    db.delete(article)
    db.commit()


@router.post("/batch-delete")
async def batch_delete_knowledge(
    ids: str = Form(..., description="逗号分隔的知识库文章 ID 列表"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN.value]))
):
    """批量删除知识库文章"""
    id_list = [int(x.strip()) for x in ids.split(',') if x.strip().isdigit()]
    if not id_list:
        raise HTTPException(status_code=400, detail="无效的知识库 ID 列表")
    
    deleted_count = db.query(Knowledge).filter(Knowledge.id.in_(id_list)).delete(synchronize_session=False)
    db.commit()
    
    return {"message": f"Successfully deleted {deleted_count} articles"}


@router.get("/batch-delete")
async def batch_delete_knowledge_get(
    ids: str = Query(..., description="逗号分隔的知识库文章 ID 列表"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN.value]))
):
    """批量删除知识库文章（GET 方式，用于前端调用）"""
    id_list = [int(x.strip()) for x in ids.split(',') if x.strip().isdigit()]
    if not id_list:
        raise HTTPException(status_code=400, detail="无效的知识库 ID 列表")
    
    deleted_count = db.query(Knowledge).filter(Knowledge.id.in_(id_list)).delete(synchronize_session=False)
    db.commit()
    
    return {"message": f"Successfully deleted {deleted_count} articles"}


@router.post("/categories", response_model=KnowledgeCategoryResponse, status_code=status.HTTP_201_CREATED)
async def create_category(
    category_data: KnowledgeCategoryCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN.value]))
):
    level = 1
    if category_data.parent_id:
        parent = db.query(KnowledgeCategory).filter(KnowledgeCategory.id == category_data.parent_id).first()
        if parent:
            level = parent.level + 1
        else:
            raise HTTPException(status_code=400, detail="Parent category not found")

    category = KnowledgeCategory(
        name=category_data.name,
        parent_id=category_data.parent_id,
        level=level
    )
    db.add(category)
    db.commit()
    db.refresh(category)
    return KnowledgeCategoryResponse.model_validate(category)


@router.put("/categories/{category_id}", response_model=KnowledgeCategoryResponse)
async def update_category(
    category_id: int,
    category_data: KnowledgeCategoryUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN.value]))
):
    category = db.query(KnowledgeCategory).filter(KnowledgeCategory.id == category_id).first()
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")

    if category_data.name:
        category.name = category_data.name
    if category_data.parent_id is not None:
        if category_data.parent_id == category_id:
            raise HTTPException(status_code=400, detail="Cannot set itself as parent")
        category.parent_id = category_data.parent_id
        level = 1
        if category_data.parent_id:
            parent = db.query(KnowledgeCategory).filter(KnowledgeCategory.id == category_data.parent_id).first()
            if parent:
                level = parent.level + 1
        category.level = level

    db.commit()
    db.refresh(category)
    return KnowledgeCategoryResponse.model_validate(category)


@router.delete("/categories/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_category(
    category_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN.value]))
):
    category = db.query(KnowledgeCategory).filter(KnowledgeCategory.id == category_id).first()
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")

    has_children = db.query(KnowledgeCategory).filter(KnowledgeCategory.parent_id == category_id).first()
    if has_children:
        raise HTTPException(status_code=400, detail="Cannot delete category with children")

    has_articles = db.query(Knowledge).filter(Knowledge.category_id == category_id).first()
    if has_articles:
        raise HTTPException(status_code=400, detail="Cannot delete category with articles")

    db.delete(category)
    db.commit()


@router.get("/{knowledge_id}/attachments/{filename}")
async def download_knowledge_attachment(
    knowledge_id: int,
    filename: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """下载知识库文章的附件"""
    article = db.query(Knowledge).filter(Knowledge.id == knowledge_id).first()
    if not article:
        raise HTTPException(status_code=404, detail="Knowledge article not found")
    
    file_path = f"uploads/knowledge/{knowledge_id}/{filename}"
    
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="File not found")
    
    return FileResponse(
        path=file_path,
        filename=filename,
        media_type="application/octet-stream"
    )

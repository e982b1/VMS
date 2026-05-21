from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Query, Form
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func
from typing import List, Optional
from io import BytesIO
from app.database import get_db
from app.models.user import User, UserRole
from app.models.asset import Asset
from app.models.asset_history import AssetHistory
from app.models.vulnerability import Vulnerability, vulnerability_assets
from app.schemas.asset import (
    AssetCreate, AssetUpdate, AssetResponse,
    AssetHistoryResponse, AssetStatistics
)
from app.utils.security import get_current_user, require_roles
from app.utils.excel import export_assets_to_excel, ExcelImporter, create_asset_template

router = APIRouter(prefix="/api/assets", tags=["资产管理"])


def _get_asset_id_int(asset_id: str) -> int:
    try:
        return int(asset_id)
    except ValueError:
        raise HTTPException(status_code=404, detail="Asset not found")


@router.get("/", response_model=List[AssetResponse])
async def list_assets(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=1000),
    keyword: Optional[str] = None,
    department: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    from sqlalchemy import func
    
    query = db.query(Asset).options(joinedload(Asset.owner))

    if keyword:
        query = query.filter(
            (Asset.ip.contains(keyword)) |
            (Asset.url.contains(keyword)) |
            (Asset.app_system.contains(keyword))
        )
    if department:
        query = query.filter(Asset.department == department)
    if current_user.role == UserRole.DEVELOPER.value:
        query = query.filter(Asset.owner_id == current_user.id)

    total = query.count()
    assets = query.offset((page - 1) * page_size).limit(page_size).all()

    # Build vulnerability statistics for each asset
    # Need to return AssetResponse objects, not dicts
    result = []
    for asset in assets:
        # Calculate vuln stats from both FK and many-to-many
        vuln_query = db.query(Vulnerability.level, func.count(func.distinct(Vulnerability.id)).label('count')).filter(
            (
                (Vulnerability.asset_id == asset.id) |
                (Vulnerability.id.in_(
                    db.query(vulnerability_assets.c.vulnerability_id).filter(
                        vulnerability_assets.c.asset_id == asset.id
                    )
                ))
            ) & (Vulnerability.status != 'closed')
        ).group_by(Vulnerability.level)
        vuln_stats_data = vuln_query.all()
        
        vuln_stats = {
            'critical': 0,
            'high': 0,
            'medium': 0,
            'low': 0,
            'info': 0,
            'total': 0
        }
        
        for stat in vuln_stats_data:
            if stat.level in vuln_stats:
                vuln_stats[stat.level] = stat.count
                vuln_stats['total'] += stat.count
        
        # Create AssetResponse with vuln_stats
        asset_response = AssetResponse.model_validate(asset)
        asset_response.vuln_stats = vuln_stats
        result.append(asset_response)
    
    return result

@router.get("/export")
async def export_assets(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = db.query(Asset).options(joinedload(Asset.owner))
    if current_user.role == UserRole.DEVELOPER.value:
        query = query.filter(Asset.owner_id == current_user.id)

    assets = query.all()
    data = []
    for asset in assets:
        data.append({
            "id": asset.id,
            "ip": asset.ip,
            "os": asset.os,
            "db_type": asset.db_type,
            "url": asset.url,
            "owner_username": asset.owner.username if asset.owner else "",
            "department": asset.department,
            "app_system": asset.app_system,
            "tech_stack": asset.tech_stack,
            "port_service": asset.port_service,
            "created_at": asset.created_at,
        })

    output = export_assets_to_excel(data)
    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=assets.xlsx"}
    )

@router.get("/template")
async def download_asset_template(
    current_user: User = Depends(require_roles([UserRole.ADMIN.value, UserRole.SECURITY.value]))
):
    output = create_asset_template()
    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=asset_template.xlsx"}
    )


@router.get("/{asset_id}", response_model=AssetResponse)
async def get_asset(
    asset_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    asset_id_int = _get_asset_id_int(asset_id)
    asset = db.query(Asset).options(joinedload(Asset.owner)).filter(Asset.id == asset_id_int).first()
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")
    return AssetResponse.model_validate(asset)


@router.post("/", response_model=AssetResponse, status_code=status.HTTP_201_CREATED)
async def create_asset(
    asset_data: AssetCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN.value, UserRole.SECURITY.value]))
):
    asset = Asset(**asset_data.model_dump(exclude_unset=True))
    db.add(asset)
    db.commit()
    db.refresh(asset)

    if asset_data.owner_id:
        _create_history(db, asset.id, "owner_id", None, asset_data.owner_id, current_user.id)

    return AssetResponse.model_validate(asset)


@router.put("/{asset_id}", response_model=AssetResponse)
async def update_asset(
    asset_id: str,
    asset_data: AssetUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN.value, UserRole.SECURITY.value]))
):
    asset_id_int = _get_asset_id_int(asset_id)
    asset = db.query(Asset).filter(Asset.id == asset_id_int).first()
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")

    update_data = asset_data.model_dump(exclude_unset=True)
    for field, new_value in update_data.items():
        old_value = getattr(asset, field)
        if old_value != new_value:
            _create_history(db, asset_id_int, field, old_value, new_value, current_user.id)
            setattr(asset, field, new_value)

    db.commit()
    db.refresh(asset)
    return AssetResponse.model_validate(asset)


@router.delete("/{asset_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_asset(
    asset_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN.value]))
):
    asset_id_int = _get_asset_id_int(asset_id)
    asset = db.query(Asset).filter(Asset.id == asset_id_int).first()
    if not asset:
        raise HTTPException(status_code=404, detail="Asset not found")

    db.delete(asset)
    db.commit()


@router.post("/batch-delete")
async def batch_delete_assets(
    ids: str = Form(..., description="逗号分隔的资产 ID 列表"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN.value]))
):
    """批量删除资产"""
    id_list = [int(x.strip()) for x in ids.split(',') if x.strip().isdigit()]
    if not id_list:
        raise HTTPException(status_code=400, detail="无效的资产 ID 列表")
    
    deleted_count = db.query(Asset).filter(Asset.id.in_(id_list)).delete(synchronize_session=False)
    db.commit()
    
    return {"message": f"Successfully deleted {deleted_count} assets"}


@router.get("/batch-delete")
async def batch_delete_assets_get(
    ids: str = Query(..., description="逗号分隔的资产 ID 列表"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN.value]))
):
    """批量删除资产（GET 方式，用于前端调用）"""
    id_list = [int(x.strip()) for x in ids.split(',') if x.strip().isdigit()]
    if not id_list:
        raise HTTPException(status_code=400, detail="无效的资产 ID 列表")
    
    deleted_count = db.query(Asset).filter(Asset.id.in_(id_list)).delete(synchronize_session=False)
    db.commit()
    
    return {"message": f"Successfully deleted {deleted_count} assets"}


@router.post("/import")
async def import_assets(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN.value]))
):
    if not file.filename.endswith(('.xlsx', '.xls')):
        raise HTTPException(status_code=400, detail="Only Excel files are supported")

    content = await file.read()
    data = ExcelImporter.read_asset_template(content)

    created_count = 0
    for row in data:
        try:
            asset = Asset(
                ip=row.get("IP地址", row.get("IP")),
                os=row.get("操作系统", row.get("OS")),
                db_type=row.get("数据库类型", row.get("DB_TYPE")),
                url=row.get("URL"),
                department=row.get("部门", row.get("DEPARTMENT")),
                app_system=row.get("应用系统", row.get("APP_SYSTEM")),
                tech_stack=row.get("技术栈", row.get("TECH_STACK")),
                port_service=row.get("端口/服务", row.get("PORT_SERVICE"))
            )
            db.add(asset)
            created_count += 1
        except Exception:
            continue

    db.commit()
    return {"message": f"Successfully imported {created_count} assets"}


@router.get("/{asset_id}/history", response_model=List[AssetHistoryResponse])
async def get_asset_history(
    asset_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    asset_id_int = _get_asset_id_int(asset_id)
    history = db.query(AssetHistory).filter(AssetHistory.asset_id == asset_id_int).order_by(AssetHistory.created_at.desc()).all()
    return [AssetHistoryResponse.model_validate(h) for h in history]


@router.get("/{asset_id}/statistics", response_model=AssetStatistics)
async def get_asset_statistics(
    asset_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    asset_id_int = _get_asset_id_int(asset_id)
    vuln_filter = (Vulnerability.asset_id == asset_id_int) | (Vulnerability.id.in_(
        db.query(vulnerability_assets.c.vulnerability_id).filter(
            vulnerability_assets.c.asset_id == asset_id_int
        )
    ))
    total = db.query(Vulnerability).filter(vuln_filter).count()
    critical = db.query(Vulnerability).filter(
        vuln_filter,
        Vulnerability.level == "critical",
        Vulnerability.status != "closed"
    ).count()
    high = db.query(Vulnerability).filter(
        vuln_filter,
        Vulnerability.level == "high",
        Vulnerability.status != "closed"
    ).count()
    medium = db.query(Vulnerability).filter(
        vuln_filter,
        Vulnerability.level == "medium",
        Vulnerability.status != "closed"
    ).count()
    low = db.query(Vulnerability).filter(
        vuln_filter,
        Vulnerability.level == "low",
        Vulnerability.status != "closed"
    ).count()
    info = db.query(Vulnerability).filter(
        vuln_filter,
        Vulnerability.level == "info",
        Vulnerability.status != "closed"
    ).count()
    open_count = db.query(Vulnerability).filter(
        vuln_filter,
        Vulnerability.status != "closed"
    ).count()
    closed_count = db.query(Vulnerability).filter(
        vuln_filter,
        Vulnerability.status == "closed"
    ).count()

    return AssetStatistics(
        total=total,
        critical_count=critical,
        high_count=high,
        medium_count=medium,
        low_count=low,
        info_count=info,
        open_count=open_count,
        closed_count=closed_count
    )


def _create_history(db: Session, asset_id: int, field_name: str, old_value, new_value, operator_id: int):
    history = AssetHistory(
        asset_id=asset_id,
        field_name=field_name,
        old_value=str(old_value) if old_value else None,
        new_value=str(new_value) if new_value else None,
        operator_id=operator_id
    )
    db.add(history)
    db.commit()

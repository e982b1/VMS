from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Query, Form, Request
from fastapi.responses import Response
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
    AssetHistoryResponse, AssetStatistics,
    SystemResponse, SystemAssetResponse,
    PaginatedAssetResponse, PaginatedSystemResponse
)
from app.utils.security import get_current_user, require_roles
from app.utils.excel import export_assets_to_excel, ExcelImporter, create_asset_template

router = APIRouter(prefix="/api/assets", tags=["资产管理"])


def _get_asset_id_int(asset_id: str) -> int:
    try:
        return int(asset_id)
    except ValueError:
        raise HTTPException(status_code=404, detail="Asset not found")


@router.get("/", response_model=PaginatedAssetResponse)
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
        asset_response = AssetResponse.from_orm(asset)
        asset_response.vuln_stats = vuln_stats
        result.append(asset_response)
    
    return {"items": result, "total": total}

@router.get("/export")
async def export_assets(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = db.query(Asset).options(joinedload(Asset.owner)).order_by(Asset.app_system, Asset.id)
    if current_user.role == UserRole.DEVELOPER.value:
        query = query.filter(Asset.owner_id == current_user.id)

    assets = query.all()
    data = []
    for idx, asset in enumerate(assets, 1):
        data.append({
            "idx": idx,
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
            "system_type": asset.system_type or "internal",
            "created_at": asset.created_at,
        })

    output = export_assets_to_excel(data)
    return Response(
        content=output.getvalue(),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=assets.xlsx"}
    )

@router.get("/template")
async def download_asset_template(
    current_user: User = Depends(require_roles([UserRole.ADMIN.value, UserRole.SECURITY.value]))
):
    output = create_asset_template()
    return Response(
        content=output.getvalue(),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=asset_template.xlsx"}
    )


# Fixed: route order, SQL query, vuln_stats
@router.get("/systems", response_model=PaginatedSystemResponse)
async def list_systems(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=1000),
    keyword: Optional[str] = None,
    department: Optional[str] = None,
    owner_id: Optional[int] = None,
    system_type: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """按应用系统分组展示资产信息，包含漏洞统计"""
    from sqlalchemy import func, distinct
    
    query = db.query(
        Asset.app_system,
        func.max(Asset.department).label('department'),
        func.max(Asset.owner_id).label('owner_id'),
        func.max(Asset.tech_stack).label('tech_stack'),
        func.max(Asset.system_type).label('system_type'),
        func.count(Asset.id).label('total_assets')
    ).filter(
        Asset.app_system.isnot(None),
        Asset.app_system != ''
    )
    
    if keyword:
        query = query.filter(
            (Asset.app_system.contains(keyword)) |
            (Asset.department.contains(keyword))
        )
    if department:
        query = query.filter(Asset.department == department)
    if owner_id:
        query = query.filter(Asset.owner_id == owner_id)
    if system_type:
        query = query.filter(Asset.system_type == system_type)
    if current_user.role == UserRole.DEVELOPER.value:
        query = query.filter(Asset.owner_id == current_user.id)
    
    query = query.group_by(Asset.app_system)
    
    total = query.count()
    systems_data = query.offset((page - 1) * page_size).limit(page_size).all()

    result = []
    for sys_data in systems_data:
        if not sys_data.app_system:
            continue
            
        app_system = sys_data.app_system
        
        owner = None
        if sys_data.owner_id:
            owner = db.query(User).filter(User.id == sys_data.owner_id).first()
        
        asset_ids_query = db.query(Asset.id).filter(Asset.app_system == app_system)
        asset_ids = [a[0] for a in asset_ids_query.all()]
        
        if asset_ids:
            vuln_ids_from_fk = db.query(Vulnerability.id).filter(
                Vulnerability.asset_id.in_(asset_ids)
            ).all()
            
            vuln_ids_from_m2m = db.query(vulnerability_assets.c.vulnerability_id).filter(
                vulnerability_assets.c.asset_id.in_(asset_ids)
            ).all()
            
            all_vuln_ids = set()
            all_vuln_ids.update([v[0] for v in vuln_ids_from_fk])
            all_vuln_ids.update([v[0] for v in vuln_ids_from_m2m])
            
            total_vulns = len(all_vuln_ids)
            
            if all_vuln_ids:
                vulns_query = db.query(Vulnerability.level, Vulnerability.status).filter(
                    Vulnerability.id.in_(list(all_vuln_ids))
                )
                vulns = vulns_query.all()
                
                critical_vulns = sum(1 for v in vulns if v[0] == 'critical' and v[1] != 'closed')
                high_vulns = sum(1 for v in vulns if v[0] == 'high' and v[1] != 'closed')
                medium_vulns = sum(1 for v in vulns if v[0] == 'medium' and v[1] != 'closed')
                low_vulns = sum(1 for v in vulns if v[0] == 'low' and v[1] != 'closed')
                info_vulns = sum(1 for v in vulns if v[0] == 'info' and v[1] != 'closed')
            else:
                critical_vulns = high_vulns = medium_vulns = low_vulns = info_vulns = 0
        else:
            total_vulns = critical_vulns = high_vulns = medium_vulns = low_vulns = info_vulns = 0
        
        system_response = SystemResponse(
            id=hash(app_system) % 100000,
            app_system=app_system,
            department=sys_data.department,
            owner_id=sys_data.owner_id,
            owner=owner,
            tech_stack=sys_data.tech_stack,
            system_type=sys_data.system_type,
            total_assets=sys_data.total_assets,
            total_vulns=total_vulns,
            critical_vulns=critical_vulns,
            high_vulns=high_vulns,
            medium_vulns=medium_vulns,
            low_vulns=low_vulns,
            info_vulns=info_vulns
        )
        result.append(system_response)
    
    return {"items": result, "total": total}


@router.get("/systems/{system_name}/assets", response_model=List[SystemAssetResponse])
async def get_system_assets(
    system_name: str,
    page: int = Query(1, ge=1),
    page_size: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取指定应用系统下的所有资产清单"""
    query = db.query(Asset).filter(Asset.app_system == system_name)
    
    if current_user.role == UserRole.DEVELOPER.value:
        query = query.filter(Asset.owner_id == current_user.id)
    
    assets = query.offset((page - 1) * page_size).limit(page_size).all()
    
    result = []
    for asset in assets:
        asset_id = asset.id
        
        vuln_ids = set()
        
        if asset_id:
            fk_vulns = db.query(Vulnerability.id).filter(Vulnerability.asset_id == asset_id).all()
            vuln_ids.update([v[0] for v in fk_vulns])
        
        if asset_id:
            m2m_vulns = db.query(vulnerability_assets.c.vulnerability_id).filter(
                vulnerability_assets.c.asset_id == asset_id
            ).all()
            vuln_ids.update([v[0] for v in m2m_vulns])
        
        total = len(vuln_ids)
        
        stats = {'critical': 0, 'high': 0, 'medium': 0, 'low': 0, 'info': 0, 'total': 0}
        if vuln_ids:
            vulns = db.query(Vulnerability.level, Vulnerability.status).filter(
                Vulnerability.id.in_(list(vuln_ids))
            ).all()
            stats = {
                'critical': sum(1 for v in vulns if v.level == 'critical' and v.status != 'closed'),
                'high': sum(1 for v in vulns if v.level == 'high' and v.status != 'closed'),
                'medium': sum(1 for v in vulns if v.level == 'medium' and v.status != 'closed'),
                'low': sum(1 for v in vulns if v.level == 'low' and v.status != 'closed'),
                'info': sum(1 for v in vulns if v.level == 'info' and v.status != 'closed'),
                'total': total
            }
        
        result.append(SystemAssetResponse(
            id=asset.id,
            ip=asset.ip,
            os=asset.os,
            db_type=asset.db_type,
            url=asset.url,
            department=asset.department,
            app_system=asset.app_system,
            tech_stack=asset.tech_stack,
            port_service=asset.port_service,
            created_at=asset.created_at,
            updated_at=asset.updated_at,
            owner=None,
            vuln_stats=stats
        ))
    
    return result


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
    return AssetResponse.from_orm(asset)


@router.post("/", response_model=AssetResponse, status_code=status.HTTP_201_CREATED)
async def create_asset(
    asset_data: AssetCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN.value, UserRole.SECURITY.value]))
):
    if asset_data.ip and asset_data.app_system:
        existing = db.query(Asset).filter(
            Asset.ip == asset_data.ip,
            Asset.app_system == asset_data.app_system
        ).first()
        if existing:
            raise HTTPException(status_code=409, detail=f"资产已存在: IP={asset_data.ip}, 系统={asset_data.app_system}")

    asset = Asset(**asset_data.dict(exclude_unset=True))
    db.add(asset)
    db.commit()
    db.refresh(asset)

    if asset_data.owner_id:
        _create_history(db, asset.id, "owner_id", None, asset_data.owner_id, current_user.id)

    return AssetResponse.from_orm(asset)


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

    update_data = asset_data.dict(exclude_unset=True)
    for field, new_value in update_data.items():
        old_value = getattr(asset, field)
        if old_value != new_value:
            _create_history(db, asset_id_int, field, old_value, new_value, current_user.id)
            setattr(asset, field, new_value)

    db.commit()
    db.refresh(asset)
    return AssetResponse.from_orm(asset)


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

    db.query(vulnerability_assets).filter(
        vulnerability_assets.c.asset_id == asset_id_int
    ).delete(synchronize_session=False)

    db.query(AssetHistory).filter(
        AssetHistory.asset_id == asset_id_int
    ).delete(synchronize_session=False)

    db.query(Vulnerability).filter(
        Vulnerability.asset_id == asset_id_int
    ).update({Vulnerability.asset_id: None}, synchronize_session=False)

    db.delete(asset)
    db.commit()


@router.post("/batch-delete")
async def batch_delete_assets(
    request: Request,
    ids: str = Form(None, description="逗号分隔的资产 ID 列表"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN.value]))
):
    """批量删除资产"""
    if not ids:
        ids = request.query_params.get("ids")
    if not ids:
        raise HTTPException(status_code=400, detail="无效的资产 ID 列表")
    id_list = [int(x.strip()) for x in ids.split(',') if x.strip().isdigit()]
    if not id_list:
        raise HTTPException(status_code=400, detail="无效的资产 ID 列表")
    
    db.query(vulnerability_assets).filter(
        vulnerability_assets.c.asset_id.in_(id_list)
    ).delete(synchronize_session=False)

    db.query(AssetHistory).filter(
        AssetHistory.asset_id.in_(id_list)
    ).delete(synchronize_session=False)

    db.query(Vulnerability).filter(
        Vulnerability.asset_id.in_(id_list)
    ).update({Vulnerability.asset_id: None}, synchronize_session=False)
    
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
    skipped_count = 0
    user_cache = {}
    
    for row in data:
        try:
            app_system = row.get("系统名称", "")
            ip_str = row.get("IP 地址", row.get("IP", ""))
            
            if not app_system and not ip_str:
                continue
            
            ips = [ip.strip() for ip in ip_str.replace(';', ',').split(',') if ip.strip()]
            
            owner_username = row.get("负责人", "")
            owner_id = None
            if owner_username:
                if owner_username not in user_cache:
                    user = db.query(User).filter(User.username == owner_username).first()
                    user_cache[owner_username] = user.id if user else None
                owner_id = user_cache[owner_username]
            
            base_data = {
                "os": row.get("操作系统", ""),
                "db_type": row.get("数据库类型", ""),
                "url": row.get("URL", ""),
                "department": row.get("部门", ""),
                "app_system": app_system,
                "tech_stack": row.get("技术栈", ""),
                "port_service": row.get("端口/服务", ""),
                "owner_id": owner_id,
                "system_type": row.get("系统类型", "internal") or "internal"
            }
            
            if not ips:
                existing = db.query(Asset).filter(
                    Asset.ip == "",
                    Asset.app_system == app_system
                ).first()
                if existing:
                    skipped_count += 1
                else:
                    asset = Asset(
                        ip="",
                        **base_data
                    )
                    db.add(asset)
                    created_count += 1
            else:
                for ip in ips:
                    existing = db.query(Asset).filter(
                        Asset.ip == ip,
                        Asset.app_system == app_system
                    ).first()
                    if existing:
                        skipped_count += 1
                        continue
                    asset = Asset(
                        ip=ip,
                        **base_data
                    )
                    db.add(asset)
                    created_count += 1
        except Exception:
            continue

    db.commit()
    return {"message": f"Successfully imported {created_count} assets, skipped {skipped_count} duplicates"}


@router.get("/{asset_id}/history", response_model=List[AssetHistoryResponse])
async def get_asset_history(
    asset_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    asset_id_int = _get_asset_id_int(asset_id)
    history = db.query(AssetHistory).filter(AssetHistory.asset_id == asset_id_int).order_by(AssetHistory.created_at.desc()).all()
    return [AssetHistoryResponse.from_orm(h) for h in history]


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


@router.delete("/system/{app_system}", status_code=status.HTTP_200_OK)
async def delete_assets_by_system(
    app_system: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN.value]))
):
    """按系统名称删除所有相关资产"""
    
    assets = db.query(Asset).filter(Asset.app_system == app_system).all()
    if not assets:
        raise HTTPException(status_code=404, detail=f"未找到系统 '{app_system}' 对应的资产")
    
    asset_ids = [a.id for a in assets]
    
    db.query(vulnerability_assets).filter(
        vulnerability_assets.c.asset_id.in_(asset_ids)
    ).delete(synchronize_session=False)
    
    db.query(AssetHistory).filter(
        AssetHistory.asset_id.in_(asset_ids)
    ).delete(synchronize_session=False)
    
    db.query(Vulnerability).filter(
        Vulnerability.asset_id.in_(asset_ids)
    ).update({Vulnerability.asset_id: None}, synchronize_session=False)
    
    deleted_count = 0
    for asset in assets:
        db.delete(asset)
        deleted_count += 1
    
    db.commit()
    return {"message": f"成功删除系统 '{app_system}' 下的 {deleted_count} 个资产"}

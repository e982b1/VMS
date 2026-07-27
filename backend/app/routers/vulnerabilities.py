import json
import os
from fastapi import APIRouter, Depends, HTTPException, status, Query, UploadFile, File, Form
from fastapi.responses import Response, FileResponse
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func, or_
from typing import List, Optional
from io import BytesIO
from datetime import datetime, date
from pydantic import BaseModel
import openpyxl
from openpyxl.styles import Font, Alignment, Border, Side
from app.database import get_db
from app.models.user import User, UserRole
from app.models.asset import Asset
from app.models.vulnerability import (
    Vulnerability, VulnerabilityLog, RetestRecord,
    VulnerabilityAttachment, VulnerabilityStatus, VulnerabilityLevel, vulnerability_assets
)
from app.models.knowledge import Knowledge
from app.schemas.vulnerability import (
    VulnerabilityCreate, VulnerabilityUpdate, VulnerabilityResponse,
    VulnerabilityLogResponse, RetestRecordCreate, RetestRecordResponse,
    VulnerabilityAssign, VulnerabilityListResponse, VulnerabilityImportRequest,
    VulnerabilityAttachmentResponse
)
from app.utils.security import get_current_user, require_roles
from app.utils.excel import create_vulnerability_template, ExcelImporter

router = APIRouter(prefix="/api/vulnerabilities", tags=["漏洞管理"])


@router.get("/", response_model=VulnerabilityListResponse)
async def list_vulnerabilities(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=1000),
    keyword: Optional[str] = None,
    level: Optional[str] = None,
    status_filter: Optional[str] = None,
    assignee_id: Optional[int] = None,
    asset_id: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = db.query(Vulnerability).options(
        joinedload(Vulnerability.asset),
        joinedload(Vulnerability.assets),
        joinedload(Vulnerability.discoverer),
        joinedload(Vulnerability.assignee)
    )

    if keyword:
        query = query.filter(
            or_(
                Vulnerability.title.contains(keyword),
                Vulnerability.description.contains(keyword),
                Vulnerability.cve_id.contains(keyword)
            )
        )
    if level:
        query = query.filter(Vulnerability.level == level)
    if status_filter:
        query = query.filter(Vulnerability.status == status_filter)
    if assignee_id:
        query = query.filter(Vulnerability.assignee_id == assignee_id)
    if asset_id:
        try:
            asset_id_int = int(asset_id)
            query = query.filter(
                (Vulnerability.asset_id == asset_id_int) |
                (Vulnerability.id.in_(
                    db.query(vulnerability_assets.c.vulnerability_id).filter(
                        vulnerability_assets.c.asset_id == asset_id_int
                    )
                ))
            )
        except ValueError:
            pass

    if current_user.role == UserRole.DEVELOPER.value:
        query = query.filter(Vulnerability.assignee_id == current_user.id)

    total = query.count()
    vulns = query.order_by(Vulnerability.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()
    
    # 批量查询附件数量
    vuln_ids = [v.id for v in vulns]
    attachment_counts = db.query(
        VulnerabilityAttachment.vulnerability_id,
        func.count(VulnerabilityAttachment.id).label('count')
    ).filter(
        VulnerabilityAttachment.vulnerability_id.in_(vuln_ids)
    ).group_by(VulnerabilityAttachment.vulnerability_id).all()
    attachment_count_map = {ac.vulnerability_id: ac.count for ac in attachment_counts}
    
    # 设置每个漏洞的附件数量，并确保 assets 回退到单一 asset
    for v in vulns:
        v.attachment_count = attachment_count_map.get(v.id, 0)
        if not v.assets and v.asset:
            v.assets = [v.asset]
    
    return VulnerabilityListResponse(total=total, items=[VulnerabilityResponse.from_orm(v) for v in vulns])


@router.get("/template")
async def download_vulnerability_template(
    current_user: User = Depends(require_roles([UserRole.ADMIN.value, UserRole.SECURITY.value]))
):
    output = create_vulnerability_template()
    return Response(
        content=output.getvalue(),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=vulnerability_template.xlsx"}
    )


@router.post("/export")
async def export_vulnerabilities(
    request_data: Optional[dict] = None,
    ids: Optional[str] = Query(None, description="逗号分隔的漏洞 ID 列表，为空时导出所有"),
    keyword: Optional[str] = None,
    level: Optional[str] = None,
    status_filter: Optional[str] = None,
    asset_id: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN.value, UserRole.SECURITY.value]))
):
    """批量导出漏洞为 Excel 文件"""
    # 支持 JSON 和 Form 两种方式
    if request_data and 'ids' in request_data:
        ids = request_data.get('ids')
    
    query = db.query(Vulnerability).options(
        joinedload(Vulnerability.asset),
        joinedload(Vulnerability.assets),
        joinedload(Vulnerability.discoverer),
        joinedload(Vulnerability.assignee)
    )
    
    # 根据 IDs 筛选
    if ids:
        id_list = [int(x.strip()) for x in ids.split(',') if x.strip().isdigit()]
        if id_list:
            query = query.filter(Vulnerability.id.in_(id_list))
    
    # 其他筛选条件
    if keyword:
        query = query.filter(
            or_(
                Vulnerability.title.contains(keyword),
                Vulnerability.description.contains(keyword),
                Vulnerability.cve_id.contains(keyword)
            )
        )
    if level:
        query = query.filter(Vulnerability.level == level)
    if status_filter:
        query = query.filter(Vulnerability.status == status_filter)
    if asset_id:
        try:
            asset_id_int = int(asset_id)
            query = query.filter(
                (Vulnerability.asset_id == asset_id_int) |
                (Vulnerability.id.in_(
                    db.query(vulnerability_assets.c.vulnerability_id).filter(
                        vulnerability_assets.c.asset_id == asset_id_int
                    )
                ))
            )
        except ValueError:
            pass
    
    # 开发人员只能导出自己的漏洞
    if current_user.role == UserRole.DEVELOPER.value:
        query = query.filter(Vulnerability.assignee_id == current_user.id)
    
    vulns = query.order_by(Vulnerability.created_at.desc()).all()
    
    # 创建 Excel
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "漏洞列表"
    
    # 表头样式
    header_font = Font(bold=True, color="FFFFFF")
    header_alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    header_fill = openpyxl.styles.PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
    thin_border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )
    
    # 表头
    headers = [
        "ID", "标题", "CVE 编号", "漏洞等级", "漏洞类型", "状态",
        "所属资产", "发现人", "处理人", "发现日期", "创建时间", "描述"
    ]
    ws.append(headers)
    
    # 设置表头样式
    for cell in ws[1]:
        cell.font = header_font
        cell.alignment = header_alignment
        cell.fill = header_fill
        cell.border = thin_border
    
    # 数据行
    for vuln in vulns:
        row = [
            vuln.id,
            vuln.title,
            vuln.cve_id or '',
            vuln.level,
            vuln.vuln_type or '',
            vuln.status,
            ', '.join(a.ip for a in vuln.assets) if vuln.assets else (vuln.asset.ip if vuln.asset else ''),
            vuln.discoverer.username if vuln.discoverer else '',
            vuln.assignee.username if vuln.assignee else '',
            str(vuln.discovered_at) if vuln.discovered_at else '',
            vuln.created_at.strftime('%Y-%m-%d %H:%M') if vuln.created_at else '',
            vuln.description or ''
        ]
        ws.append(row)
    
    # 设置列宽
    column_widths = [10, 40, 20, 12, 20, 15, 30, 15, 15, 15, 20, 80]
    for i, width in enumerate(column_widths, 1):
        ws.column_dimensions[openpyxl.utils.get_column_letter(i)].width = width
    
    # 设置所有单元格边框
    for row in ws.iter_rows(min_row=2, max_row=ws.max_row, min_col=1, max_col=ws.max_column):
        for cell in row:
            cell.border = thin_border
    
    # 输出
    output = BytesIO()
    wb.save(output)
    output.seek(0)
    
    return Response(
        content=output.getvalue(),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename=vulnerabilities_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"}
    )


@router.get("/{vuln_id}", response_model=VulnerabilityResponse)
async def get_vulnerability(
    vuln_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    vuln = db.query(Vulnerability).options(
        joinedload(Vulnerability.asset),
        joinedload(Vulnerability.assets),
        joinedload(Vulnerability.discoverer),
        joinedload(Vulnerability.assignee)
    ).filter(Vulnerability.id == vuln_id).first()

    if not vuln:
        raise HTTPException(status_code=404, detail="Vulnerability not found")

    # 计算附件数量
    vuln.attachment_count = db.query(VulnerabilityAttachment).filter(
        VulnerabilityAttachment.vulnerability_id == vuln_id
    ).count()

    # 如果没有多对多关联资产，回退到单一 asset_id 关联
    if not vuln.assets and vuln.asset:
        vuln.assets = [vuln.asset]

    return VulnerabilityResponse.from_orm(vuln)


@router.post("/", response_model=VulnerabilityResponse, status_code=status.HTTP_201_CREATED)
async def create_vulnerability(
    vuln_data: VulnerabilityCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN.value, UserRole.SECURITY.value]))
):
    vuln_dict = vuln_data.dict(exclude_unset=True, exclude={'asset_ids'})
    vuln_dict['discoverer_id'] = current_user.id
    vuln_dict['status'] = VulnerabilityStatus.SUBMITTED.value

    if vuln_data.asset_ids and len(vuln_data.asset_ids) > 0:
        validated_asset_ids = []
        for aid in vuln_data.asset_ids:
            asset = db.query(Asset).filter(Asset.id == aid).first()
            if not asset:
                raise HTTPException(status_code=400, detail=f"Asset with id {aid} not found")
            validated_asset_ids.append(aid)
        vuln_dict['asset_id'] = validated_asset_ids[0]
    else:
        validated_asset_ids = []

    vuln = Vulnerability(**vuln_dict)
    db.add(vuln)
    db.flush()

    for aid in validated_asset_ids:
        stmt = vulnerability_assets.insert().values(vulnerability_id=vuln.id, asset_id=aid)
        db.execute(stmt)

    db.commit()
    db.refresh(vuln)

    _create_log(db, vuln.id, current_user.id, "created", f"漏洞由 {current_user.username} 创建")

    if validated_asset_ids:
        primary_asset = db.query(Asset).filter(Asset.id == validated_asset_ids[0]).first()
        if primary_asset and primary_asset.owner_id:
            vuln.assignee_id = primary_asset.owner_id
            vuln.status = VulnerabilityStatus.ASSIGNED.value
            db.commit()
            db.refresh(vuln)
            _create_log(db, vuln.id, current_user.id, "auto_assigned", f"自动分配给资产负责人 {primary_asset.owner.username}")

    return VulnerabilityResponse.from_orm(vuln)


@router.post("/import")
async def import_vulnerabilities(
    import_data: VulnerabilityImportRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN.value, UserRole.SECURITY.value]))
):
    created_count = 0
    vuln_asset_map = []
    for item in import_data.vulnerabilities:
        asset_ids = []
        if item.asset_ip and isinstance(item.asset_ip, str):
            ips = [ip.strip() for ip in item.asset_ip.replace(';', ',').split(',') if ip.strip()]
            for ip in ips:
                asset = db.query(Asset).filter(Asset.ip == ip).first()
                if asset:
                    asset_ids.append(asset.id)

        discovered_at = None
        if item.discovered_at:
            try:
                discovered_at = datetime.strptime(item.discovered_at, "%Y-%m-%d").date()
            except:
                discovered_at = date.today()
        else:
            discovered_at = date.today()

        vuln = Vulnerability(
            title=item.title,
            description=item.description,
            cve_id=item.cve_id,
            source=item.source,
            level=item.level,
            vuln_type=item.vuln_type,
            affected_version=item.affected_version,
            asset_id=asset_ids[0] if asset_ids else None,
            discovered_at=discovered_at,
            discoverer_id=current_user.id,
            status=VulnerabilityStatus.SUBMITTED.value
        )
        db.add(vuln)
        db.flush()
        if len(asset_ids) > 1:
            vuln_asset_map.append((vuln.id, asset_ids))
        created_count += 1

    db.commit()
    for vuln_id, a_ids in vuln_asset_map:
        for a_id in a_ids:
            db.execute(vulnerability_assets.insert().values(vulnerability_id=vuln_id, asset_id=a_id))
    if vuln_asset_map:
        db.commit()
    return {"message": f"Successfully imported {created_count} vulnerabilities"}


@router.post("/import/excel")
async def import_vulnerabilities_excel(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN.value, UserRole.SECURITY.value]))
):
    if not file.filename.endswith(('.xlsx', '.xls')):
        raise HTTPException(status_code=400, detail="Only Excel files are supported")

    content = await file.read()
    data = ExcelImporter.read_vulnerability_template(content)
    
    # 调试日志：打印读取到的数据
    import logging
    logger = logging.getLogger(__name__)
    logger.info(f"Excel 读取到 {len(data)} 行数据")
    if len(data) > 0:
        logger.info(f"第一行数据：{data[0]}")

    created_count = 0
    vuln_asset_map = []
    for row in data:
        asset_ids = []
        asset_ip = row.get("资产 IP") or row.get("资产IP") or row.get("asset_ip") or row.get("资产 IP 地址")
        if asset_ip and isinstance(asset_ip, str):
            ips = [ip.strip() for ip in asset_ip.replace(';', ',').split(',') if ip.strip()]
            for ip in ips:
                asset = db.query(Asset).filter(Asset.ip == ip).first()
                if asset:
                    asset_ids.append(asset.id)

        # 提取发现日期
        discovered_at = None
        discovered_at_str = row.get("发现日期") or row.get("discovered_at")
        if discovered_at_str:
            try:
                if isinstance(discovered_at_str, str):
                    discovered_at = datetime.strptime(discovered_at_str.strip(), "%Y-%m-%d").date()
                else:
                    discovered_at = discovered_at_str
            except:
                discovered_at = date.today()
        else:
            discovered_at = date.today()

        # 提取 CVE 编号（支持多种列名）
        cve_id = row.get("CVE 编号") or row.get("CVE 编号 ") or row.get("cve_id") or row.get("cve")
        if cve_id and isinstance(cve_id, str):
            cve_id = cve_id.strip()

        # 提取修复建议
        solution = row.get("修复建议") or row.get("修复建议 ") or row.get("solution") or row.get("修复方案")
        if solution and isinstance(solution, str):
            solution = solution.strip()

        # 提取影响版本
        affected_version = row.get("影响版本") or row.get("affected_version")
        if affected_version and isinstance(affected_version, str):
            affected_version = affected_version.strip()

        vuln = Vulnerability(
            title=row.get("漏洞标题", "").strip() if isinstance(row.get("漏洞标题"), str) else row.get("漏洞标题", ""),
            description=row.get("描述", "").strip() if isinstance(row.get("描述"), str) else row.get("描述", ""),
            solution=solution,
            cve_id=cve_id,
            source=row.get("来源", "").strip() if isinstance(row.get("来源"), str) else row.get("来源", ""),
            level=row.get("等级", row.get("level", "medium")),
            vuln_type=row.get("类型", "").strip() if isinstance(row.get("类型"), str) else row.get("类型", ""),
            affected_version=affected_version,
            asset_id=asset_ids[0] if asset_ids else None,
            discovered_at=discovered_at,
            discoverer_id=current_user.id,
            status=VulnerabilityStatus.SUBMITTED.value
        )
        db.add(vuln)
        db.flush()
        if len(asset_ids) > 1:
            vuln_asset_map.append((vuln.id, asset_ids))
        created_count += 1

    db.commit()
    for vuln_id, a_ids in vuln_asset_map:
        for a_id in a_ids:
            db.execute(vulnerability_assets.insert().values(vulnerability_id=vuln_id, asset_id=a_id))
    if vuln_asset_map:
        db.commit()
    return {"message": f"Successfully imported {created_count} vulnerabilities"}


@router.put("/{vuln_id}", response_model=VulnerabilityResponse)
async def update_vulnerability(
    vuln_id: int,
    vuln_data: VulnerabilityUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN.value, UserRole.SECURITY.value]))
):
    vuln = db.query(Vulnerability).filter(Vulnerability.id == vuln_id).first()
    if not vuln:
        raise HTTPException(status_code=404, detail="Vulnerability not found")

    update_data = vuln_data.dict(exclude_unset=True, exclude={'asset_ids'})
    for field, new_value in update_data.items():
        old_value = getattr(vuln, field)
        if old_value != new_value:
            setattr(vuln, field, new_value)

    if vuln_data.asset_ids is not None:
        db.execute(
            vulnerability_assets.delete().where(
                vulnerability_assets.c.vulnerability_id == vuln_id
            )
        )
        for aid in vuln_data.asset_ids:
            asset = db.query(Asset).filter(Asset.id == aid).first()
            if not asset:
                raise HTTPException(status_code=400, detail=f"Asset with id {aid} not found")
            db.execute(
                vulnerability_assets.insert().values(vulnerability_id=vuln_id, asset_id=aid)
            )
        vuln.asset_id = vuln_data.asset_ids[0] if vuln_data.asset_ids else None
        if vuln_data.asset_ids:
            primary_asset = db.query(Asset).filter(Asset.id == vuln_data.asset_ids[0]).first()
            if primary_asset and primary_asset.owner_id and not vuln.assignee_id:
                vuln.assignee_id = primary_asset.owner_id

    db.commit()
    db.refresh(vuln)
    _create_log(db, vuln.id, current_user.id, "updated", f"漏洞信息被 {current_user.username} 更新")
    return VulnerabilityResponse.from_orm(vuln)


@router.delete("/{vuln_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_vulnerability(
    vuln_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN.value]))
):
    vuln = db.query(Vulnerability).filter(Vulnerability.id == vuln_id).first()
    if not vuln:
        raise HTTPException(status_code=404, detail="Vulnerability not found")

    db.delete(vuln)
    db.commit()


class VulnerabilityAssign(BaseModel):
    assignee_id: int


class BulkAssignRequest(BaseModel):
    vulnerability_ids: List[int]
    assignee_id: int


class BulkDeleteRequest(BaseModel):
    vulnerability_ids: List[int]


@router.put("/{vuln_id}/assign", response_model=VulnerabilityResponse)
async def assign_vulnerability(
    vuln_id: int,
    assign_data: VulnerabilityAssign,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN.value, UserRole.SECURITY.value]))
):
    vuln = db.query(Vulnerability).filter(Vulnerability.id == vuln_id).first()
    if not vuln:
        raise HTTPException(status_code=404, detail="Vulnerability not found")

    assignee = db.query(User).filter(User.id == assign_data.assignee_id).first()
    if not assignee:
        raise HTTPException(status_code=400, detail="Assignee not found")

    old_assignee_id = vuln.assignee_id
    vuln.assignee_id = assign_data.assignee_id
    vuln.status = VulnerabilityStatus.ASSIGNED.value

    db.commit()
    db.refresh(vuln)

    assignee_name = assignee.username
    _create_log(db, vuln.id, current_user.id, "assigned", f"漏洞被分配给 {assignee_name}")
    return VulnerabilityResponse.from_orm(vuln)


@router.post("/bulk-assign", response_model=dict)
async def bulk_assign_vulnerabilities(
    request: BulkAssignRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN.value, UserRole.SECURITY.value]))
):
    assignee = db.query(User).filter(User.id == request.assignee_id).first()
    if not assignee:
        raise HTTPException(status_code=400, detail="接收入不存在")
    
    success_count = 0
    for vuln_id in request.vulnerability_ids:
        vuln = db.query(Vulnerability).filter(Vulnerability.id == vuln_id).first()
        if vuln:
            vuln.assignee_id = request.assignee_id
            vuln.status = VulnerabilityStatus.ASSIGNED.value
            _create_log(db, vuln.id, current_user.id, "bulk_assigned", f"漏洞被批量分配给 {assignee.username}")
            success_count += 1
    
    db.commit()
    return {"message": f"成功分派 {success_count} 个漏洞", "success_count": success_count}


@router.post("/bulk-delete", response_model=dict)
async def bulk_delete_vulnerabilities(
    request: BulkDeleteRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN.value]))
):
    success_count = 0
    for vuln_id in request.vulnerability_ids:
        vuln = db.query(Vulnerability).filter(Vulnerability.id == vuln_id).first()
        if vuln:
            # 只允许删除已关闭的漏洞，或没有分配处理人的漏洞
            if vuln.assignee_id and vuln.status != VulnerabilityStatus.CLOSED.value:
                continue
            _create_log(db, vuln.id, current_user.id, "deleted", f"漏洞被管理员删除")
            db.delete(vuln)
            success_count += 1

    db.commit()
    return {"message": f"成功删除 {success_count} 个漏洞", "success_count": success_count}


@router.put("/{vuln_id}/fix", response_model=VulnerabilityResponse)
async def mark_as_fixed(
    vuln_id: int,
    description: str = Form(""),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    vuln = db.query(Vulnerability).filter(Vulnerability.id == vuln_id).first()
    if not vuln:
        raise HTTPException(status_code=404, detail="Vulnerability not found")

    if current_user.role != UserRole.ADMIN.value and vuln.assignee_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not assigned to you")

    vuln.status = VulnerabilityStatus.RETEST.value
    vuln.resolution = description.strip() if description else None
    db.commit()
    db.refresh(vuln)

    log_content = f"漏洞被 {current_user.username} 标记为已修复，等待复测"
    if description and description.strip():
        log_content += f"。修复说明：{description.strip()}"
    _create_log(db, vuln.id, current_user.id, "fixed", log_content)
    return VulnerabilityResponse.from_orm(vuln)


@router.put("/{vuln_id}/fix-with-attachment", response_model=VulnerabilityResponse)
async def mark_as_fixed_with_attachment(
    vuln_id: int,
    description: str = Form(...),
    files: List[UploadFile] = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    vuln = db.query(Vulnerability).filter(Vulnerability.id == vuln_id).first()
    if not vuln:
        raise HTTPException(status_code=404, detail="Vulnerability not found")

    if current_user.role != UserRole.ADMIN.value and vuln.assignee_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not assigned to you")
    
    if not description or not description.strip():
        raise HTTPException(status_code=400, detail="修复说明不能为空")
    
    if not files or len(files) == 0:
        raise HTTPException(status_code=400, detail="至少需要上传一个附件")

    # 允许的扩展名
    allowed_extensions = ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.pdf', '.doc', '.docx', '.xls', '.xlsx', '.ppt', '.pptx', '.zip', '.rar', '.txt']

    vuln.status = VulnerabilityStatus.RETEST.value
    
    upload_dir = os.path.abspath(f"uploads/vulnerabilities/{vuln_id}")
    os.makedirs(upload_dir, exist_ok=True)
    
    for file in files:
        # 检查文件扩展名
        ext = os.path.splitext(file.filename)[1].lower()
        if ext not in allowed_extensions:
            raise HTTPException(status_code=400, detail=f"不支持的文件类型：{ext}。支持的类型：{', '.join(allowed_extensions)}")
        
        safe_filename = f"{datetime.now().strftime('%Y%m%d%H%M%S')}{current_user.id}_{file.filename}"
        file_path = os.path.join(upload_dir, safe_filename)
        
        try:
            content = await file.read()
            with open(file_path, "wb") as buffer:
                buffer.write(content)
            
            attachment = VulnerabilityAttachment(
                vulnerability_id=vuln_id,
                filename=file.filename,
                file_path=file_path,
                file_type=file.content_type if file.content_type else ext,
                uploaded_by=current_user.id
            )
            db.add(attachment)
        except Exception as e:
            db.rollback()
            raise HTTPException(status_code=500, detail=f"文件上传失败：{str(e)}")
    
    db.commit()
    db.refresh(vuln)

    _create_log(db, vuln.id, current_user.id, "fixed", f"漏洞被 {current_user.username} 标记为已修复，等待复测。修复说明：{description}")
    return VulnerabilityResponse.from_orm(vuln)


@router.put("/{vuln_id}/retest", response_model=VulnerabilityResponse)
async def submit_retest(
    vuln_id: int,
    retest_data: RetestRecordCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN.value, UserRole.SECURITY.value]))
):
    vuln = db.query(Vulnerability).filter(Vulnerability.id == vuln_id).first()
    if not vuln:
        raise HTTPException(status_code=404, detail="Vulnerability not found")

    retest = RetestRecord(
        vulnerability_id=vuln_id,
        operator_id=current_user.id,
        result=retest_data.result,
        reason=retest_data.reason
    )
    db.add(retest)

    if retest_data.result == "pass":
        vuln.status = VulnerabilityStatus.CLOSED.value
        vuln.closed_at = datetime.utcnow()
        _create_log(db, vuln.id, current_user.id, "retest_pass", f"复测通过，漏洞关闭。原因：{retest_data.reason or '无'}")
    else:
        vuln.status = VulnerabilityStatus.ASSIGNED.value
        _create_log(db, vuln.id, current_user.id, "retest_fail", f"复测不通过，已退回给处理人继续修复。原因：{retest_data.reason or '无'}")

    db.commit()
    db.refresh(vuln)
    return VulnerabilityResponse.from_orm(vuln)


@router.put("/{vuln_id}/close", response_model=VulnerabilityResponse)
async def close_vulnerability(
    vuln_id: int,
    reason: str = Form(...),
    files: List[UploadFile] = File(default=[]),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN.value, UserRole.SECURITY.value]))
):
    vuln = db.query(Vulnerability).filter(Vulnerability.id == vuln_id).first()
    if not vuln:
        raise HTTPException(status_code=404, detail="Vulnerability not found")

    if not reason or not reason.strip():
        raise HTTPException(status_code=400, detail="关闭原因不能为空")

    vuln.status = VulnerabilityStatus.CLOSED.value
    vuln.closed_at = datetime.utcnow()
    vuln.resolution = reason.strip()
    db.commit()
    db.refresh(vuln)

    reason_text = f"。关闭原因：{reason}"
    
    if files and len(files) > 0:
        allowed_extensions = ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.pdf', '.doc', '.docx', '.xls', '.xlsx', '.ppt', '.pptx', '.zip', '.rar', '.txt']
        upload_dir = os.path.abspath(f"uploads/vulnerabilities/{vuln_id}")
        os.makedirs(upload_dir, exist_ok=True)
        
        for file in files:
            ext = os.path.splitext(file.filename)[1].lower()
            if ext not in allowed_extensions:
                raise HTTPException(status_code=400, detail=f"不支持的文件类型：{ext}。支持的类型：{', '.join(allowed_extensions)}")
            
            safe_filename = f"{datetime.now().strftime('%Y%m%d%H%M%S')}{current_user.id}_{file.filename}"
            file_path = os.path.join(upload_dir, safe_filename)
            
            try:
                content = await file.read()
                with open(file_path, "wb") as buffer:
                    buffer.write(content)
                
                attachment = VulnerabilityAttachment(
                    vulnerability_id=vuln_id,
                    filename=file.filename,
                    file_path=file_path,
                    file_type=file.content_type if file.content_type else ext,
                    uploaded_by=current_user.id
                )
                db.add(attachment)
                reason_text += f"。上传了 {len(files)} 个附件"
            except Exception:
                raise HTTPException(status_code=500, detail="文件上传失败")
    
    _create_log(db, vuln.id, current_user.id, "closed", f"漏洞被 {current_user.username} 手动关闭{reason_text}")
    return VulnerabilityResponse.from_orm(vuln)


@router.get("/{vuln_id}/logs", response_model=List[VulnerabilityLogResponse])
async def get_vulnerability_logs(
    vuln_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    logs = db.query(VulnerabilityLog).filter(
        VulnerabilityLog.vulnerability_id == vuln_id
    ).order_by(VulnerabilityLog.created_at.desc()).all()
    return [VulnerabilityLogResponse.from_orm(log) for log in logs]


@router.get("/{vuln_id}/retests", response_model=List[RetestRecordResponse])
async def get_retest_records(
    vuln_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    retests = db.query(RetestRecord).filter(
        RetestRecord.vulnerability_id == vuln_id
    ).order_by(RetestRecord.created_at.desc()).all()
    return [RetestRecordResponse.from_orm(r) for r in retests]


@router.get("/{vuln_id}/attachments", response_model=List[VulnerabilityAttachmentResponse])
async def get_attachments(
    vuln_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    attachments = db.query(VulnerabilityAttachment).filter(
        VulnerabilityAttachment.vulnerability_id == vuln_id
    ).order_by(VulnerabilityAttachment.created_at.desc()).all()
    return [VulnerabilityAttachmentResponse.from_orm(att) for att in attachments]


@router.get("/{vuln_id}/attachments/{att_id}/download")
async def download_attachment(
    vuln_id: int,
    att_id: int,
    token: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    attachment = db.query(VulnerabilityAttachment).filter(
        VulnerabilityAttachment.id == att_id,
        VulnerabilityAttachment.vulnerability_id == vuln_id
    ).first()
    
    if not attachment:
        raise HTTPException(status_code=404, detail="Attachment not found")
    
    if not os.path.exists(attachment.file_path):
        raise HTTPException(status_code=404, detail="File not found")
    
    return FileResponse(
        path=attachment.file_path,
        filename=attachment.filename,
        media_type=attachment.file_type or "application/octet-stream"
    )


@router.get("/{vuln_id}/attachments/{att_id}/preview")
async def preview_attachment(
    vuln_id: int,
    att_id: int,
    token: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    attachment = db.query(VulnerabilityAttachment).filter(
        VulnerabilityAttachment.id == att_id,
        VulnerabilityAttachment.vulnerability_id == vuln_id
    ).first()
    
    if not attachment:
        raise HTTPException(status_code=404, detail="Attachment not found")
    
    if not os.path.exists(attachment.file_path):
        raise HTTPException(status_code=404, detail="File not found")
    
    content_type = attachment.file_type or "application/octet-stream"
    
    # 图片内联预览
    if content_type.startswith("image/"):
        file_bytes = open(attachment.file_path, "rb").read()
        return Response(content=file_bytes, media_type=content_type)
    
    # PDF 内联预览
    if content_type == "application/pdf":
        file_bytes = open(attachment.file_path, "rb").read()
        return Response(
            content=file_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f"inline; filename={attachment.filename}"}
        )
    
    # 文本文件内联预览（返回原文供前端展示）
    if content_type.startswith("text/") or any(
        attachment.filename.lower().endswith(ext) for ext in [".txt", ".log", ".csv", ".json", ".xml", ".html", ".htm", ".md"]
    ):
        file_bytes = open(attachment.file_path, "rb").read()
        return Response(content=file_bytes, media_type="text/plain; charset=utf-8")
    
    return Response(
        content=json.dumps({"message": "该文件类型不支持在线预览，请下载查看", "file_type": content_type}),
        media_type="application/json"
    )


@router.post("/{vuln_id}/attachments")
async def upload_attachment(
    vuln_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN.value, UserRole.SECURITY.value]))
):
    vuln = db.query(Vulnerability).filter(Vulnerability.id == vuln_id).first()
    if not vuln:
        raise HTTPException(status_code=404, detail="Vulnerability not found")

    import os
    import uuid
    
    # 允许的扩展名
    allowed_extensions = ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.pdf', '.doc', '.docx', '.xls', '.xlsx', '.ppt', '.pptx', '.zip', '.rar', '.txt']
    
    upload_dir = os.path.abspath("uploads/vulnerabilities")
    os.makedirs(upload_dir, exist_ok=True)

    # 检查文件扩展名
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in allowed_extensions:
        raise HTTPException(status_code=400, detail=f"不支持的文件类型：{ext}。支持的类型：{', '.join(allowed_extensions)}")
    
    filename = f"{uuid.uuid4()}{ext}"
    file_path = os.path.join(upload_dir, filename)

    with open(file_path, "wb") as f:
        content = await file.read()
        f.write(content)

    attachment = VulnerabilityAttachment(
        vulnerability_id=vuln_id,
        filename=file.filename,
        file_path=file_path,
        file_type=file.content_type or ext,
        uploaded_by=current_user.id
    )
    db.add(attachment)
    db.commit()

    _create_log(db, vuln.id, current_user.id, "attachment", f"上传了附件：{file.filename}")
    return {"filename": file.filename, "file_path": file_path}


@router.post("/{vuln_id}/to-knowledge")
async def convert_to_knowledge(
    vuln_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN.value, UserRole.SECURITY.value]))
):
    vuln = db.query(Vulnerability).filter(Vulnerability.id == vuln_id).first()
    if not vuln:
        raise HTTPException(status_code=404, detail="Vulnerability not found")

    if vuln.status != VulnerabilityStatus.CLOSED.value:
        raise HTTPException(status_code=400, detail="Only closed vulnerabilities can be converted to knowledge")
    
    if vuln.converted_to_knowledge:
        raise HTTPException(status_code=400, detail="该漏洞已转为知识库文章")

    content = f"""# {vuln.title}

## 漏洞信息
- **CVE 编号**: {vuln.cve_id or 'N/A'}
- **漏洞等级**: {vuln.level}
- **漏洞类型**: {vuln.vuln_type or 'N/A'}
- **来源**: {vuln.source or 'N/A'}
- **发现日期**: {vuln.discovered_at or 'N/A'}

## 漏洞描述
{vuln.description or '无'}

## 修复方案
（请填写修复方案）

## 经验教训
（请填写经验教训）

## 附件文件
（以下为漏洞处置过程中的附件）
"""

    knowledge = Knowledge(
        title=vuln.title,
        content=content,
        author_id=current_user.id,
        related_types=vuln.vuln_type,
        source_vulnerability_id=vuln.id
    )
    db.add(knowledge)
    
    # 复制漏洞附件到知识库
    import os
    import shutil
    attachments = db.query(VulnerabilityAttachment).filter(
        VulnerabilityAttachment.vulnerability_id == vuln_id
    ).all()
    
    if attachments:
        content += "\n\n"
        for att in attachments:
            if os.path.exists(att.file_path):
                # 复制文件到知识库目录
                knowledge_att_dir = f"uploads/knowledge/{knowledge.id}"
                os.makedirs(knowledge_att_dir, exist_ok=True)
                dest_path = os.path.join(knowledge_att_dir, os.path.basename(att.file_path))
                shutil.copy2(att.file_path, dest_path)
                
                # 在文章内容中记录附件信息
                content += f"- [{att.filename}](/api/knowledge/{knowledge.id}/attachments/{os.path.basename(att.file_path)})\n"
    
    # 更新内容
    knowledge.content = content
    
    # 标记漏洞已转换
    vuln.converted_to_knowledge = True
    
    db.commit()
    db.refresh(knowledge)

    _create_log(db, vuln.id, current_user.id, "to_knowledge", f"漏洞已转为知识库文章，ID：{knowledge.id}")
    return {"knowledge_id": knowledge.id, "message": "Successfully converted to knowledge", "attachments_copied": len(attachments)}


def _create_log(db: Session, vulnerability_id: int, operator_id: int, action: str, content: str):
    log = VulnerabilityLog(
        vulnerability_id=vulnerability_id,
        operator_id=operator_id,
        action=action,
        content=content
    )
    db.add(log)
    db.commit()

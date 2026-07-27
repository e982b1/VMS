from fastapi import APIRouter, Depends, HTTPException, status, Query, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
import logging

from app.database import get_db, SessionLocal
from app.models.user import User, UserRole
from app.models.scanner import Scanner, ScannerTask, ScannerStatus, ScannerType
from app.models.notification import NotificationConfig
from app.schemas.scanner import (
    ScannerCreate,
    ScannerUpdate,
    ScannerResponse,
    ScannerListResponse,
    ScannerTestConnectionRequest,
    ScannerTestConnectionResponse,
    ScannerTaskCreate,
    ScannerTaskResponse,
    ScannerTaskListResponse,
)
from app.utils.security import get_current_user, require_roles
from app.services.scanner_service import create_scanner_client
from app.services.notification_service import notification_service
from app.services.vulnerability_service import VulnerabilityService
from app.schemas.notification import ScannerTaskCreateWithNotify, ScannerTaskWithNotify

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/scanners", tags=["扫描器管理"])


@router.get("/", response_model=ScannerListResponse)
async def list_scanners(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    keyword: Optional[str] = None,
    scanner_type: Optional[str] = None,
    scanner_status: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取扫描器列表"""
    query = db.query(Scanner)
    
    if keyword:
        query = query.filter(
            (Scanner.name.contains(keyword)) |
            (Scanner.ip_address.contains(keyword))
        )
    
    if scanner_type:
        query = query.filter(Scanner.scanner_type == scanner_type)
    
    if scanner_status:
        query = query.filter(Scanner.status == scanner_status)
    
    total = query.count()
    scanners = query.order_by(Scanner.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()

    return ScannerListResponse(total=total, items=[ScannerResponse.from_orm(s) for s in scanners])


@router.get("/{scanner_id}", response_model=ScannerResponse)
async def get_scanner(
    scanner_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取扫描器详情"""
    scanner = db.query(Scanner).filter(Scanner.id == scanner_id).first()
    if not scanner:
        raise HTTPException(status_code=404, detail="扫描器不存在")
    
    return ScannerResponse.from_orm(scanner)


@router.post("/", response_model=ScannerResponse, status_code=status.HTTP_201_CREATED)
async def create_scanner(
    scanner_data: ScannerCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN.value]))
):
    """创建扫描器"""
    # 检查是否已存在相同 IP 的扫描器
    existing = db.query(Scanner).filter(
        Scanner.ip_address == scanner_data.ip_address,
        Scanner.port == scanner_data.port
    ).first()
    
    if existing:
        raise HTTPException(status_code=400, detail="该 IP 和端口的扫描器已存在")
    
    scanner = Scanner(**scanner_data.dict())
    db.add(scanner)
    db.commit()
    db.refresh(scanner)
    
    return ScannerResponse.from_orm(scanner)


@router.put("/{scanner_id}", response_model=ScannerResponse)
async def update_scanner(
    scanner_id: int,
    scanner_data: ScannerUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN.value]))
):
    """更新扫描器"""
    scanner = db.query(Scanner).filter(Scanner.id == scanner_id).first()
    if not scanner:
        raise HTTPException(status_code=404, detail="扫描器不存在")
    
    update_data = scanner_data.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(scanner, field, value)
    
    db.commit()
    db.refresh(scanner)
    return ScannerResponse.from_orm(scanner)


@router.delete("/{scanner_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_scanner(
    scanner_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN.value]))
):
    """删除扫描器"""
    scanner = db.query(Scanner).filter(Scanner.id == scanner_id).first()
    if not scanner:
        raise HTTPException(status_code=404, detail="扫描器不存在")
    
    # 检查是否有关联的任务
    task_count = db.query(ScannerTask).filter(ScannerTask.scanner_id == scanner_id).count()
    if task_count > 0:
        raise HTTPException(status_code=400, detail="该扫描器还有关联的任务，无法删除")
    
    db.delete(scanner)
    db.commit()


@router.post("/test-connection", response_model=ScannerTestConnectionResponse)
async def test_scanner_connection(
    test_data: ScannerTestConnectionRequest,
    current_user: User = Depends(require_roles([UserRole.ADMIN.value]))
):
    """测试扫描器连接"""
    async with create_scanner_client(
        test_data.ip_address,
        test_data.port,
        test_data.username,
        test_data.password,
        test_data.scanner_type if hasattr(test_data, 'scanner_type') else ScannerType.RSAS.value
    ) as client:
        result = await client.test_connection()
        return ScannerTestConnectionResponse(**result)


@router.post("/{scanner_id}/test-connection", response_model=ScannerTestConnectionResponse)
async def test_scanner_connection_by_id(
    scanner_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN.value]))
):
    """测试已保存的扫描器连接"""
    scanner = db.query(Scanner).filter(Scanner.id == scanner_id).first()
    if not scanner:
        raise HTTPException(status_code=404, detail="扫描器不存在")
    
    async with create_scanner_client(
        scanner.ip_address,
        scanner.port,
        scanner.username,
        scanner.password,
        scanner.scanner_type
    ) as client:
        result = await client.test_connection()
        
        # 更新扫描器状态
        if result["success"]:
            scanner.status = ScannerStatus.ONLINE.value
            scanner.last_checked_at = datetime.utcnow()
        else:
            scanner.status = ScannerStatus.ERROR.value
            scanner.last_checked_at = datetime.utcnow()
        
        db.commit()
        
        return ScannerTestConnectionResponse(**result)


@router.post("/{scanner_id}/scan", response_model=dict)
async def create_scan_task(
    scanner_id: int,
    task_data: ScannerTaskCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN.value, UserRole.SECURITY.value]))
):
    """在指定扫描器上创建扫描任务"""
    scanner = db.query(Scanner).filter(Scanner.id == scanner_id).first()
    if not scanner:
        raise HTTPException(status_code=404, detail="扫描器不存在")
    
    if scanner.scanner_type == ScannerType.HIDS.value:
        raise HTTPException(status_code=400, detail="HIDS 系统不支持创建扫描任务，请使用导入漏洞功能")
    
    async with create_scanner_client(
        scanner.ip_address,
        scanner.port,
        scanner.username,
        scanner.password,
        scanner.scanner_type
    ) as client:
        result = await client.create_vuln_task(
            name=task_data.task_name,
            targets=task_data.targets,
            template_id=task_data.template_id
        )
        
        if result["success"]:
            # 保存任务到数据库
            scanner_task = ScannerTask(
                scanner_id=scanner_id,
                task_name=task_data.task_name,
                task_type="vul",  # TODO: 支持其他类型
                targets=task_data.targets,
                template_id=task_data.template_id,
                scanner_task_id=result.get("task_id"),
                status="running",
                start_time=datetime.utcnow()
            )
            db.add(scanner_task)
            db.commit()
            db.refresh(scanner_task)
            
            return {
                "message": "扫描任务创建成功",
                "task_id": scanner_task.id,
                "scanner_task_id": result.get("task_id")
            }
        else:
            raise HTTPException(status_code=400, detail=result.get("message", "创建任务失败"))


@router.get("/{scanner_id}/tasks", response_model=ScannerTaskListResponse)
async def list_scanner_tasks(
    scanner_id: int,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status_filter: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取扫描器的任务列表"""
    query = db.query(ScannerTask).filter(ScannerTask.scanner_id == scanner_id)
    
    if status_filter:
        query = query.filter(ScannerTask.status == status_filter)
    
    total = query.count()
    tasks = query.order_by(ScannerTask.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()

    return ScannerTaskListResponse(
        total=total,
        items=[ScannerTaskResponse.from_orm(t) for t in tasks]
    )


@router.get("/tasks/{task_id}", response_model=ScannerTaskResponse)
async def get_scanner_task(
    task_id: int,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取扫描任务详情"""
    task = db.query(ScannerTask).filter(ScannerTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    if task.status == "running" and task.scanner_task_id:
        scanner = db.query(Scanner).filter(Scanner.id == task.scanner_id).first()
        if scanner:
            async with create_scanner_client(
                scanner.ip_address,
                scanner.port,
                scanner.username,
                scanner.password,
                scanner.scanner_type
            ) as client:
                result = await client.get_task_status(str(task.scanner_task_id))
                if result["success"]:
                    task_data = result.get("data", {})
                    task.progress = task_data.get("process", 0)
                    
                    # 更新任务状态
                    scanner_status = task_data.get("status", -1)
                    status_map = {
                        0: "pending",
                        2: "running",
                        4: "completed",
                        5: "paused",
                        8: "failed"
                    }
                    old_status = task.status
                    task.status = status_map.get(scanner_status, task.status)
                    
                    if task.status in ["completed", "failed"] and old_status == "running":
                        task.end_time = datetime.utcnow()

                        if task.status == "completed" and task.vuln_import_status == "pending":
                            background_tasks.add_task(_auto_import_vulns, task.id)

                        if task.notify_enabled:
                            background_tasks.add_task(
                                _send_scan_notification, task.id, current_user.id
                            )
                    
                    db.commit()
    
    return ScannerTaskResponse.from_orm(task)


@router.post("/tasks/{task_id}/pause")
async def pause_scanner_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN.value, UserRole.SECURITY.value]))
):
    """暂停扫描任务"""
    task = db.query(ScannerTask).filter(ScannerTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    if not task.scanner_task_id:
        raise HTTPException(status_code=400, detail="任务未关联扫描器任务 ID")
    
    scanner = db.query(Scanner).filter(Scanner.id == task.scanner_id).first()
    if not scanner:
        raise HTTPException(status_code=404, detail="扫描器不存在")
    
    async with create_scanner_client(
        scanner.ip_address,
        scanner.port,
        scanner.username,
        scanner.password,
        scanner.scanner_type
    ) as client:
        result = await client.pause_task(str(task.scanner_task_id))
        
        if result["success"]:
            task.status = "paused"
            db.commit()
            return {"message": "任务暂停成功"}
        else:
            raise HTTPException(status_code=400, detail=result.get("message", "暂停任务失败"))


@router.post("/tasks/{task_id}/resume")
async def resume_scanner_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN.value, UserRole.SECURITY.value]))
):
    """继续扫描任务"""
    task = db.query(ScannerTask).filter(ScannerTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    if not task.scanner_task_id:
        raise HTTPException(status_code=400, detail="任务未关联扫描器任务 ID")
    
    scanner = db.query(Scanner).filter(Scanner.id == task.scanner_id).first()
    if not scanner:
        raise HTTPException(status_code=404, detail="扫描器不存在")
    
    async with create_scanner_client(
        scanner.ip_address,
        scanner.port,
        scanner.username,
        scanner.password,
        scanner.scanner_type
    ) as client:
        result = await client.resume_task(str(task.scanner_task_id))
        
        if result["success"]:
            task.status = "running"
            db.commit()
            return {"message": "任务继续成功"}
        else:
            raise HTTPException(status_code=400, detail=result.get("message", "继续任务失败"))


@router.post("/tasks/{task_id}/stop")
async def stop_scanner_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN.value, UserRole.SECURITY.value]))
):
    """停止扫描任务"""
    task = db.query(ScannerTask).filter(ScannerTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    if not task.scanner_task_id:
        raise HTTPException(status_code=400, detail="任务未关联扫描器任务 ID")
    
    scanner = db.query(Scanner).filter(Scanner.id == task.scanner_id).first()
    if not scanner:
        raise HTTPException(status_code=404, detail="扫描器不存在")
    
    async with create_scanner_client(
        scanner.ip_address,
        scanner.port,
        scanner.username,
        scanner.password,
        scanner.scanner_type
    ) as client:
        result = await client.stop_task(str(task.scanner_task_id))
        
        if result["success"]:
            task.status = "failed"
            task.end_time = datetime.utcnow()
            db.commit()
            return {"message": "任务停止成功"}
        else:
            raise HTTPException(status_code=400, detail=result.get("message", "停止任务失败"))


@router.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_scanner_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN.value]))
):
    """删除扫描任务"""
    task = db.query(ScannerTask).filter(ScannerTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    if task.scanner_task_id:
        scanner = db.query(Scanner).filter(Scanner.id == task.scanner_id).first()
        if scanner:
            async with create_scanner_client(
                scanner.ip_address,
                scanner.port,
                scanner.username,
                scanner.password,
                scanner.scanner_type
            ) as client:
                await client.delete_task(str(task.scanner_task_id))
    
    db.delete(task)
    db.commit()


@router.post("/{scanner_id}/scan-enhanced", response_model=dict)
async def create_scan_task_enhanced(
    scanner_id: int,
    task_data: ScannerTaskCreateWithNotify,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN.value, UserRole.SECURITY.value]))
):
    """创建扫描任务（支持通知和自动导入）"""
    scanner = db.query(Scanner).filter(Scanner.id == scanner_id).first()
    if not scanner:
        raise HTTPException(status_code=404, detail="扫描器不存在")
    
    if scanner.scanner_type == ScannerType.HIDS.value:
        raise HTTPException(status_code=400, detail="HIDS 系统不支持创建扫描任务，请使用导入漏洞功能")
    
    async with create_scanner_client(
        scanner.ip_address,
        scanner.port,
        scanner.username,
        scanner.password,
        scanner.scanner_type
    ) as client:
        result = await client.create_vuln_task(
            name=task_data.task_name,
            targets=task_data.targets,
            template_id=task_data.template_id
        )
        
        if result["success"]:
            scanner_task = ScannerTask(
                scanner_id=scanner_id,
                task_name=task_data.task_name,
                task_type="vul",
                targets=task_data.targets,
                template_id=task_data.template_id,
                scanner_task_id=result.get("task_id"),
                status="running",
                start_time=datetime.utcnow(),
                notify_enabled=task_data.notify_enabled,
                notify_receivers=task_data.notify_receivers if task_data.notify_receivers else [],
                notify_channels=task_data.notify_channels if task_data.notify_channels else ["email", "dingtalk"],
                vuln_import_status="pending" if task_data.auto_import_vulns else "disabled"
            )
            db.add(scanner_task)
            db.commit()
            db.refresh(scanner_task)
            
            return {
                "message": "扫描任务创建成功",
                "task_id": scanner_task.id,
                "scanner_task_id": result.get("task_id")
            }
        else:
            raise HTTPException(status_code=400, detail=result.get("message", "创建任务失败"))


@router.post("/tasks/{task_id}/import-vulns")
async def import_vulns_from_task(
    task_id: int,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles([UserRole.ADMIN.value, UserRole.SECURITY.value]))
):
    """手动触发漏洞导入"""
    task = db.query(ScannerTask).filter(ScannerTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    scanner = db.query(Scanner).filter(Scanner.id == task.scanner_id).first()
    if not scanner:
        raise HTTPException(status_code=404, detail="扫描器不存在")
    
    async with create_scanner_client(
        scanner.ip_address,
        scanner.port,
        scanner.username,
        scanner.password,
        scanner.scanner_type
    ) as client:
        if scanner.scanner_type == ScannerType.HIDS.value:
            result = await client.get_vulnerabilities()
        else:
            if task.status != "completed":
                raise HTTPException(status_code=400, detail="任务未完成，无法导入漏洞")
            if not task.scanner_task_id:
                raise HTTPException(status_code=400, detail="任务未关联扫描器任务 ID")
            result = await client.get_task_vul_list(str(task.scanner_task_id))
        
        if not result["success"]:
            raise HTTPException(status_code=400, detail=result.get("message", "获取漏洞列表失败"))
        
        vuln_list = result.get("data", [])
        vuln_service = VulnerabilityService(db)
        import_result = await vuln_service.import_from_scan_result(
            task_id, vuln_list, source_type=scanner.scanner_type
        )
        
        return {
            "message": "漏洞导入完成",
            "result": import_result.to_dict()
        }


@router.get("/tasks/{task_id}/vulns")
async def get_task_vulns(
    task_id: int,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取扫描任务导入的漏洞列表"""
    task = db.query(ScannerTask).filter(ScannerTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    vuln_service = VulnerabilityService(db)
    vulns = vuln_service.get_task_vulns(task_id, skip, limit)
    total = vuln_service.count_task_vulns(task_id)
    
    return {
        "total": total,
        "items": [
            {
                "id": v.id,
                "title": v.title,
                "level": v.level,
                "status": v.status,
                "asset_ip": v.asset.ip if v.asset else None,
                "created_at": v.created_at
            }
            for v in vulns
        ]
    }


async def _auto_import_vulns(task_id: int):
    """后台任务：从扫描结果自动导入漏洞到漏洞管理模块"""
    db = SessionLocal()
    try:
        task = db.query(ScannerTask).filter(ScannerTask.id == task_id).first()
        if not task:
            return

        if task.vuln_import_status != "pending":
            return

        scanner = db.query(Scanner).filter(Scanner.id == task.scanner_id).first()
        if not scanner:
            task.vuln_import_status = "failed"
            task.import_error = "扫描器不存在"
            db.commit()
            return

        async with create_scanner_client(
            scanner.ip_address, scanner.port,
            scanner.username, scanner.password,
            scanner.scanner_type
        ) as client:
            if scanner.scanner_type == ScannerType.HIDS.value:
                result = await client.get_vulnerabilities()
            else:
                if not task.scanner_task_id:
                    return
                result = await client.get_task_vul_list(str(task.scanner_task_id))
            
            if result["success"]:
                vuln_list = result.get("data", [])
                vuln_service = VulnerabilityService(db)
                import_result = await vuln_service.import_from_scan_result(
                    task_id, vuln_list, source_type=scanner.scanner_type
                )
                logger.info(
                    f"Auto-import for task {task_id}: "
                    f"success={import_result.success_count}, "
                    f"skipped={import_result.skipped_count}, "
                    f"failed={import_result.failed_count}"
                )
            else:
                task.vuln_import_status = "failed"
                task.import_error = result.get("message", "获取漏洞列表失败")
                db.commit()
    except Exception as e:
        logger.error(f"Auto-import failed for task {task_id}: {e}")
        try:
            task = db.query(ScannerTask).filter(ScannerTask.id == task_id).first()
            if task:
                task.vuln_import_status = "failed"
                task.import_error = str(e)
                db.commit()
        except Exception:
            pass
    finally:
        db.close()


async def _send_scan_notification(task_id: int, user_id: int):
    """后台任务：通过独立的 DB session 发送扫描完成通知"""
    db = SessionLocal()
    try:
        task = db.query(ScannerTask).filter(ScannerTask.id == task_id).first()
        if not task or not task.notify_enabled:
            return

        receivers = task.notify_receivers if task.notify_receivers else None
        channels = task.notify_channels if task.notify_channels else None

        default_config = db.query(NotificationConfig).filter(
            NotificationConfig.is_default == True
        ).first()

        if not receivers and default_config:
            receivers = default_config.default_receivers

        if not channels and default_config:
            channels = []
            if default_config.smtp_enabled:
                channels.append("email")
            if default_config.dingtalk_enabled:
                channels.append("dingtalk")

        if not receivers and not channels:
            return

        smtp_config = None
        dingtalk_config = None

        if default_config:
            smtp_config = {
                "smtp_enabled": default_config.smtp_enabled,
                "smtp_host": default_config.smtp_host,
                "smtp_port": default_config.smtp_port,
                "smtp_user": default_config.smtp_user,
                "smtp_password": default_config.smtp_password,
                "smtp_from": default_config.smtp_from,
            }
            dingtalk_config = {
                "dingtalk_enabled": default_config.dingtalk_enabled,
                "dingtalk_webhook": default_config.dingtalk_webhook,
                "dingtalk_secret": default_config.dingtalk_secret,
            }

        vuln_count = None
        if task.status == "completed" and task.vuln_import_status == "completed":
            vuln_count = task.vuln_import_count

        await notification_service.send_scan_complete_notification(
            db=db,
            user_id=user_id,
            task_name=task.task_name,
            task_id=task.id,
            status=task.status,
            start_time=task.start_time,
            end_time=task.end_time,
            vuln_count=vuln_count,
            error_message=task.error_message if task.status == "failed" else None,
            receivers=receivers,
            channels=channels,
            smtp_config=smtp_config,
            dingtalk_config=dingtalk_config,
        )
    except Exception as e:
        logger.error(f"Notification failed for task {task_id}: {e}")
    finally:
        db.close()


@router.get("/tasks/{task_id}/sync-status")
async def sync_task_status(
    task_id: int,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """同步任务状态并触发通知和导入"""
    task = db.query(ScannerTask).filter(ScannerTask.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    if not task.scanner_task_id:
        raise HTTPException(status_code=400, detail="任务未关联扫描器任务 ID")
    
    scanner = db.query(Scanner).filter(Scanner.id == task.scanner_id).first()
    if not scanner:
        raise HTTPException(status_code=404, detail="扫描器不存在")
    
    if scanner.scanner_type == ScannerType.HIDS.value:
        raise HTTPException(status_code=400, detail="HIDS 系统不支持同步任务状态")
    
    async with create_scanner_client(
        scanner.ip_address,
        scanner.port,
        scanner.username,
        scanner.password,
        scanner.scanner_type
    ) as client:
        result = await client.get_task_status(str(task.scanner_task_id))
        
        if result["success"]:
            task_data = result.get("data", {})
            task.progress = task_data.get("process", 0)
            
            scanner_status = task_data.get("status", -1)
            status_map = {
                0: "pending",
                2: "running",
                4: "completed",
                5: "paused",
                8: "failed"
            }
            old_status = task.status
            task.status = status_map.get(scanner_status, task.status)
            
            if task.status in ["completed", "failed"] and old_status == "running":
                task.end_time = datetime.utcnow()

                if task.status == "completed" and task.vuln_import_status == "pending":
                    background_tasks.add_task(_auto_import_vulns, task.id)

                if task.notify_enabled:
                    background_tasks.add_task(
                        _send_scan_notification, task.id, current_user.id
                    )

            db.commit()

    return ScannerTaskWithNotify.from_orm(task)

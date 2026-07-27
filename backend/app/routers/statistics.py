from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, or_
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta
from app.database import get_db
from app.models.user import User, UserRole
from app.models.asset import Asset
from app.models.vulnerability import Vulnerability, VulnerabilityStatus, VulnerabilityLevel, vulnerability_assets
from app.models.dictionary import DataDictionary
from app.utils.security import get_current_user, require_roles

router = APIRouter(prefix="/api/statistics", tags=["统计分析"])


def _get_label_map(db: Session, category: str) -> dict:
    items = db.query(DataDictionary).filter(
        DataDictionary.category == category,
        DataDictionary.is_active == 1
    ).all()
    return {item.code: item.name for item in items if item.code}


@router.get("/overview")
async def get_overview(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    total = db.query(Vulnerability).count()
    submitted = db.query(Vulnerability).filter(Vulnerability.status == VulnerabilityStatus.SUBMITTED.value).count()
    assigned = db.query(Vulnerability).filter(Vulnerability.status == VulnerabilityStatus.ASSIGNED.value).count()
    fixing = db.query(Vulnerability).filter(Vulnerability.status == VulnerabilityStatus.FIXING.value).count()
    retest = db.query(Vulnerability).filter(Vulnerability.status == VulnerabilityStatus.RETEST.value).count()
    closed = db.query(Vulnerability).filter(Vulnerability.status == VulnerabilityStatus.CLOSED.value).count()

    return {
        "total": total,
        "pending": submitted + assigned,
        "processing": fixing + retest,
        "closed": closed
    }


@router.get("/trend")
async def get_trend(
    days: int = Query(30, ge=7, le=365),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    end_date = datetime.utcnow().date()
    start_date = end_date - timedelta(days=days)

    results = []
    current_date = start_date
    while current_date <= end_date:
        next_date = current_date + timedelta(days=1)
        count = db.query(Vulnerability).filter(
            Vulnerability.discovered_at >= current_date,
            Vulnerability.discovered_at < next_date
        ).count()
        results.append({
            "date": current_date.isoformat(),
            "count": count
        })
        current_date = next_date

    return {"trend": results, "days": days}


@router.get("/risk-distribution")
async def get_risk_distribution(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    results = db.query(
        Vulnerability.level,
        func.count(Vulnerability.id)
    ).filter(
        Vulnerability.status != VulnerabilityStatus.CLOSED.value
    ).group_by(Vulnerability.level).all()

    label_map = _get_label_map(db, "vuln_level")
    if not label_map:
        label_map = {"critical": "严重", "high": "高危", "medium": "中危", "low": "低危", "info": "信息"}

    data = {}
    labels = {}
    for level, count in results:
        data[level] = count
        labels[level] = label_map.get(level, level)

    for level_key in label_map:
        if level_key not in data:
            data[level_key] = 0
            labels[level_key] = label_map[level_key]

    return {"data": data, "labels": labels}


@router.get("/developers")
async def get_developer_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    developers = db.query(User).filter(User.role == UserRole.DEVELOPER.value).all()

    results = []
    for dev in developers:
        fixed_count = db.query(Vulnerability).filter(
            Vulnerability.assignee_id == dev.id,
            Vulnerability.status == VulnerabilityStatus.CLOSED.value
        ).count()

        total_assigned = db.query(Vulnerability).filter(
            Vulnerability.assignee_id == dev.id
        ).count()

        fixed_vulns = db.query(Vulnerability).filter(
            Vulnerability.assignee_id == dev.id,
            Vulnerability.status == VulnerabilityStatus.CLOSED.value
        ).all()

        total_fix_time = 0
        for v in fixed_vulns:
            if v.updated_at and v.created_at:
                total_fix_time += (v.updated_at - v.created_at).total_seconds()

        avg_fix_time = total_fix_time / fixed_count if fixed_count > 0 else 0

        retest_count = db.query(Vulnerability).filter(
            Vulnerability.assignee_id == dev.id
        ).count()

        retest_pass_count = 0
        for v in fixed_vulns:
            retests = db.query(Vulnerability).filter(Vulnerability.id == v.id).first()
            if retests and retests.status == VulnerabilityStatus.CLOSED.value:
                retest_pass_count += 1

        pass_rate = (retest_pass_count / fixed_count * 100) if fixed_count > 0 else 0

        results.append({
            "user_id": dev.id,
            "username": dev.username,
            "department": dev.department,
            "fixed_count": fixed_count,
            "avg_fix_time_hours": round(avg_fix_time / 3600, 2),
            "pass_rate": round(pass_rate, 2)
        })

    results.sort(key=lambda x: x["fixed_count"], reverse=True)
    return results


@router.get("/departments")
async def get_department_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    departments = db.query(Asset.department).distinct().all()
    departments = [d[0] for d in departments if d[0]]

    dict_items = db.query(DataDictionary).filter(
        DataDictionary.category == "department",
        DataDictionary.is_active == 1
    ).all()
    dept_label_map = {}
    for item in dict_items:
        if item.code:
            dept_label_map[item.code] = item.name
        if item.name:
            dept_label_map[item.name] = item.name

    results = []
    for dept in departments:
        display_name = dept_label_map.get(dept, dept)

        total = db.query(Vulnerability).join(Asset).filter(Asset.department == dept).count()
        closed = db.query(Vulnerability).join(Asset).filter(
            Asset.department == dept,
            Vulnerability.status == VulnerabilityStatus.CLOSED.value
        ).count()

        repair_rate = (closed / total * 100) if total > 0 else 0

        results.append({
            "department": display_name,
            "total": total,
            "closed": closed,
            "repair_rate": round(repair_rate, 2)
        })

    results.sort(key=lambda x: x["total"], reverse=True)
    return results


@router.get("/assets/risk")
async def get_asset_risk_distribution(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    label_map = _get_label_map(db, "vuln_level")
    level_weights = {
        "critical": 10,
        "high": 5,
        "medium": 2,
        "low": 1,
    }

    assets = db.query(Asset).all()
    asset_ids = [a.id for a in assets]
    if not asset_ids:
        return []

    vuln_counts = db.query(
        Vulnerability.asset_id,
        Vulnerability.level,
        func.count(Vulnerability.id)
    ).filter(
        Vulnerability.asset_id.in_(asset_ids),
        Vulnerability.status != VulnerabilityStatus.CLOSED.value
    ).group_by(Vulnerability.asset_id, Vulnerability.level).all()

    asset_vulns = {}
    for asset_id, level, count in vuln_counts:
        if asset_id not in asset_vulns:
            asset_vulns[asset_id] = {}
        asset_vulns[asset_id][level] = count

    results = []
    for asset in assets:
        levels = asset_vulns.get(asset.id, {})
        critical = levels.get("critical", 0)
        high = levels.get("high", 0)
        medium = levels.get("medium", 0)
        low = levels.get("low", 0)
        risk_score = critical * 10 + high * 5 + medium * 2 + low * 1

        results.append({
            "asset_id": asset.id,
            "ip": asset.ip,
            "app_system": asset.app_system,
            "risk_score": risk_score,
            "critical": critical,
            "high": high,
            "medium": medium,
            "low": low
        })

    return results


@router.get("/assets/top-risk")
async def get_top_risk_assets(
    limit: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    assets = db.query(Asset).all()
    asset_ids = [a.id for a in assets]
    if not asset_ids:
        return []

    vuln_counts = db.query(
        Vulnerability.asset_id,
        Vulnerability.level,
        func.count(Vulnerability.id)
    ).filter(
        Vulnerability.asset_id.in_(asset_ids),
        Vulnerability.status != VulnerabilityStatus.CLOSED.value
    ).group_by(Vulnerability.asset_id, Vulnerability.level).all()

    asset_vulns = {}
    for asset_id, level, count in vuln_counts:
        if asset_id not in asset_vulns:
            asset_vulns[asset_id] = {}
        asset_vulns[asset_id][level] = count

    results = []
    for asset in assets:
        levels = asset_vulns.get(asset.id, {})
        critical = levels.get("critical", 0)
        high = levels.get("high", 0)
        medium = levels.get("medium", 0)
        low = levels.get("low", 0)
        risk_score = critical * 10 + high * 5 + medium * 2 + low * 1

        if risk_score > 0:
            results.append({
                "asset_id": asset.id,
                "ip": asset.ip,
                "app_system": asset.app_system,
                "risk_score": risk_score,
                "critical": critical,
                "high": high,
                "medium": medium,
                "low": low
            })

    results.sort(key=lambda x: x["risk_score"], reverse=True)
    return results[:limit]


@router.get("/vulnerability-types")
async def get_vulnerability_type_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        vuln_types_dict = {}
        dict_types = db.query(DataDictionary).filter(
            DataDictionary.category == "vuln_type",
            DataDictionary.is_active == 1
        ).all()
        
        for dt in dict_types:
            vuln_types_dict[dt.name] = dt

        unique_vuln_types = db.query(Vulnerability.vuln_type).distinct().all()
        unique_vuln_types = [v[0] for v in unique_vuln_types if v[0]]

        results = []
        for vuln_type_name in unique_vuln_types:
            vtype = vuln_types_dict.get(vuln_type_name)
            
            total = db.query(Vulnerability).filter(
                Vulnerability.vuln_type == vuln_type_name
            ).count()

            closed = db.query(Vulnerability).filter(
                Vulnerability.vuln_type == vuln_type_name,
                Vulnerability.status == VulnerabilityStatus.CLOSED.value
            ).count()

            critical = db.query(Vulnerability).filter(
                Vulnerability.vuln_type == vuln_type_name,
                Vulnerability.level == VulnerabilityLevel.CRITICAL.value,
                Vulnerability.status != VulnerabilityStatus.CLOSED.value
            ).count()

            high = db.query(Vulnerability).filter(
                Vulnerability.vuln_type == vuln_type_name,
                Vulnerability.level == VulnerabilityLevel.HIGH.value,
                Vulnerability.status != VulnerabilityStatus.CLOSED.value
            ).count()

            if vtype:
                results.append({
                    "type_id": vtype.id,
                    "type_name": vtype.name,
                    "type_label": vtype.description or vtype.name,
                    "total": total,
                    "closed": closed,
                    "open": total - closed,
                    "critical": critical,
                    "high": high
                })
            else:
                results.append({
                    "type_id": None,
                    "type_name": vuln_type_name,
                    "type_label": vuln_type_name,
                    "total": total,
                    "closed": closed,
                    "open": total - closed,
                    "critical": critical,
                    "high": high
                })

        results.sort(key=lambda x: x["total"], reverse=True)
        return results
    except Exception as e:
        import traceback
        traceback.print_exc()
        return {"error": str(e), "details": traceback.format_exc()}

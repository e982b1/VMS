from sqlalchemy.orm import Session
from fastapi import HTTPException
from typing import Optional
from app.models.asset import Asset
from app.models.vulnerability import VulnerabilitySource
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class AssetService:
    def __init__(self, db: Session):
        self.db = db
    
    def get_by_ip(self, ip: str) -> Optional[Asset]:
        """根据 IP 获取资产"""
        return self.db.query(Asset).filter(Asset.ip == ip).first()
    
    async def get_or_create_by_ip(self, ip: str) -> Asset:
        """
        根据 IP 获取资产，不存在则创建
        
        自动创建的资产只包含 IP，其他字段为空
        """
        asset = self.get_by_ip(ip)
        
        if asset:
            return asset
        
        try:
            asset = Asset(
                ip=ip,
                source=VulnerabilitySource.AUTO_SCAN.value
            )
            self.db.add(asset)
            self.db.commit()
            self.db.refresh(asset)
            
            logger.info(f"自动创建资产：{ip}")
            return asset
            
        except Exception as e:
            logger.error(f"创建资产失败 {ip}: {e}")
            self.db.rollback()
            
            asset = self.get_by_ip(ip)
            if asset:
                return asset
            
            raise HTTPException(
                status_code=500,
                detail=f"无法创建资产：{ip}"
            )
    
    def create(self, asset_data: dict) -> Asset:
        """创建资产"""
        asset = Asset(**asset_data)
        self.db.add(asset)
        self.db.commit()
        self.db.refresh(asset)
        return asset
    
    def update(self, asset_id: int, update_data: dict) -> Optional[Asset]:
        """更新资产"""
        asset = self.db.query(Asset).filter(Asset.id == asset_id).first()
        if not asset:
            return None
        
        for key, value in update_data.items():
            if value is not None:
                setattr(asset, key, value)
        
        self.db.commit()
        self.db.refresh(asset)
        return asset


from fastapi import HTTPException

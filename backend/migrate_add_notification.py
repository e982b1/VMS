"""
数据库迁移脚本 - 添加扫描器通知和漏洞自动导入功能

迁移内容:
1. 创建 notification_configs 表
2. ScannerTask 表新增通知相关字段
3. Vulnerability 表新增扫描相关字段
4. 创建 notifications 表 (站内通知)

运行方式:
    python migrate_add_notification.py
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from sqlalchemy import create_engine, text, inspect
from app.database import Base, engine
from app.models.notification import NotificationConfig
from app.models.scanner import Scanner, ScannerTask
from app.models.vulnerability import Vulnerability
from app.models.notification_internal import Notification, NotificationType


def table_exists(table_name: str) -> bool:
    """检查表是否存在"""
    inspector = inspect(engine)
    return table_name in inspector.get_table_names()


def column_exists(table_name: str, column_name: str) -> bool:
    """检查列是否存在"""
    inspector = inspect(engine)
    if not table_exists(table_name):
        return False
    
    columns = [col['name'] for col in inspector.get_columns(table_name)]
    return column_name in columns


def create_notification_configs_table():
    """创建通知配置表"""
    if table_exists("notification_configs"):
        print("✓ 表 notification_configs 已存在")
        return
    
    print("创建表 notification_configs ...")
    NotificationConfig.__table__.create(engine)
    print("✓ 表 notification_configs 创建成功")


def add_scanner_task_columns():
    """为 ScannerTask 表添加新字段"""
    table_name = "scanner_tasks"
    columns_to_add = {
        "notify_enabled": "BOOLEAN DEFAULT TRUE",
        "notify_receivers": "JSON",
        "notify_channels": "JSON",
        "vuln_import_status": "VARCHAR(20) DEFAULT 'pending'",
        "vuln_import_count": "INTEGER DEFAULT 0",
        "import_error": "TEXT"
    }
    
    with engine.connect() as conn:
        for column_name, column_type in columns_to_add.items():
            if column_exists(table_name, column_name):
                print(f"✓ 列 {table_name}.{column_name} 已存在")
            else:
                print(f"添加列 {table_name}.{column_name} ...")
                conn.execute(text(f"ALTER TABLE {table_name} ADD COLUMN {column_name} {column_type}"))
                conn.commit()
                print(f"✓ 列 {table_name}.{column_name} 添加成功")


def add_vulnerability_columns():
    """为 Vulnerability 表添加新字段"""
    table_name = "vulnerabilities"
    columns_to_add = {
        "scanner_task_id": "INTEGER",
        "scan_vuln_id": "VARCHAR(100)",
        "solution": "TEXT",
        "cve_ids": "JSON"
    }
    
    with engine.connect() as conn:
        for column_name, column_type in columns_to_add.items():
            if column_exists(table_name, column_name):
                print(f"✓ 列 {table_name}.{column_name} 已存在")
            else:
                print(f"添加列 {table_name}.{column_name} ...")
                conn.execute(text(f"ALTER TABLE {table_name} ADD COLUMN {column_name} {column_type}"))
                conn.commit()
                print(f"✓ 列 {table_name}.{column_name} 添加成功")
        
        if not column_exists(table_name, "source"):
            print("添加列 vulnerabilities.source ...")
            conn.execute(text("ALTER TABLE vulnerabilities ADD COLUMN source VARCHAR(50) DEFAULT 'manual'"))
            conn.commit()
            print("✓ 列 vulnerabilities.source 添加成功")
        
        index_name = "ix_vulnerabilities_scanner_task_id"
        print(f"检查索引 {index_name} ...")
        indexes = inspect(engine).get_indexes(table_name)
        index_exists = any(idx['name'] == index_name for idx in indexes)
        
        if not index_exists:
            print(f"创建索引 {index_name} ...")
            conn.execute(text(f"CREATE INDEX {index_name} ON {table_name} (scanner_task_id)"))
            conn.commit()
            print(f"✓ 索引 {index_name} 创建成功")


def create_default_notification_config():
    """创建默认通知配置"""
    from sqlalchemy.orm import Session
    
    with Session(engine) as session:
        existing = session.query(NotificationConfig).filter(
            NotificationConfig.is_default == True
        ).first()
        
        if existing:
            print("✓ 默认通知配置已存在")
            return
        
        print("创建默认通知配置 ...")
        default_config = NotificationConfig(
            name="默认配置",
            is_default=True,
            smtp_enabled=False,
            dingtalk_enabled=False
        )
        session.add(default_config)
        session.commit()
        print("✓ 默认通知配置创建成功")


def create_internal_notifications_table():
    """创建站内通知表"""
    if table_exists("notifications"):
        print("✓ 表 notifications 已存在")
        return
    
    print("创建表 notifications ...")
    Notification.__table__.create(engine)
    print("✓ 表 notifications 创建成功")


def main():
    print("=" * 60)
    print("数据库迁移 - 扫描器通知和漏洞自动导入功能")
    print("=" * 60)
    print()
    
    try:
        create_notification_configs_table()
        print()
        
        add_scanner_task_columns()
        print()
        
        add_vulnerability_columns()
        print()
        
        create_default_notification_config()
        print()
        
        create_internal_notifications_table()
        print()
        
        print("=" * 60)
        print("✓ 迁移完成")
        print("=" * 60)
        
    except Exception as e:
        print("=" * 60)
        print(f"✗ 迁移失败：{e}")
        print("=" * 60)
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()

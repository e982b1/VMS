"""迁移脚本: 为 vulnerabilities 表添加 affected_version 字段"""
import sys
sys.path.insert(0, '.')

from sqlalchemy import text
from app.database import engine


def migrate():
    with engine.connect() as conn:
        result = conn.execute(text(
            "SELECT COUNT(*) FROM information_schema.COLUMNS "
            "WHERE TABLE_SCHEMA = DATABASE() "
            "AND TABLE_NAME = 'vulnerabilities' "
            "AND COLUMN_NAME = 'affected_version'"
        ))
        exists = result.scalar() > 0

        if exists:
            print("Column 'affected_version' already exists, skipping.")
            return

        conn.execute(text(
            "ALTER TABLE vulnerabilities "
            "ADD COLUMN affected_version VARCHAR(500) NULL "
            "COMMENT '影响版本'"
        ))
        conn.commit()
        print("Added column 'affected_version' to vulnerabilities table.")


if __name__ == '__main__':
    migrate()

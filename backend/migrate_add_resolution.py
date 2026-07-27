"""迁移脚本: 为 vulnerabilities 表添加 resolution 字段"""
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
            "AND COLUMN_NAME = 'resolution'"
        ))
        exists = result.scalar() > 0

        if exists:
            print("Column 'resolution' already exists, skipping.")
            return

        conn.execute(text(
            "ALTER TABLE vulnerabilities "
            "ADD COLUMN resolution VARCHAR(100) NULL "
            "COMMENT '关闭原因: verified_fixed/risk_accepted/false_positive'"
        ))
        conn.commit()
        print("Added column 'resolution' to vulnerabilities table.")


if __name__ == '__main__':
    migrate()

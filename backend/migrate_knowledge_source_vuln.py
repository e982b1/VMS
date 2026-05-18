#!/usr/bin/env python
"""
迁移脚本：添加 source_vulnerability_id 字段到 knowledge 表
"""
import pymysql
import os

# 从环境变量读取数据库配置
db_config = {
    'host': os.getenv('DB_HOST', 'localhost'),
    'port': int(os.getenv('DB_PORT', 3306)),
    'user': os.getenv('DB_USER', 'root'),
    'password': os.getenv('DB_PASSWORD', 'root123'),
    'database': os.getenv('DB_NAME', 'vms')
}

print(f"Connecting to database: {db_config['host']}:{db_config['port']}/{db_config['database']}")

try:
    conn = pymysql.connect(**db_config)
    cursor = conn.cursor()
    
    # 检查字段是否已存在
    cursor.execute("""
        SELECT COLUMN_NAME 
        FROM INFORMATION_SCHEMA.COLUMNS 
        WHERE TABLE_SCHEMA = %s 
        AND TABLE_NAME = 'knowledge' 
        AND COLUMN_NAME = 'source_vulnerability_id'
    """, (db_config['database'],))
    
    result = cursor.fetchone()
    if result:
        print("✓ Column 'source_vulnerability_id' already exists")
    else:
        # 添加字段
        print("Adding 'source_vulnerability_id' column to knowledge table...")
        cursor.execute("""
            ALTER TABLE knowledge 
            ADD COLUMN source_vulnerability_id INT NULL,
            ADD INDEX idx_source_vulnerability_id (source_vulnerability_id)
        """)
        conn.commit()
        print("✓ Column added successfully!")
    
except Exception as e:
    print(f"✗ Error: {e}")
    raise
finally:
    if 'cursor' in locals():
        cursor.close()
    if 'conn' in locals():
        conn.close()

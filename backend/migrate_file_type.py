#!/usr/bin/env python
"""
迁移脚本：修改 vulnerability_attachments 表的 file_type 字段长度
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
    
    # 检查当前字段定义
    cursor.execute("""
        SELECT COLUMN_TYPE 
        FROM INFORMATION_SCHEMA.COLUMNS 
        WHERE TABLE_SCHEMA = %s 
        AND TABLE_NAME = 'vulnerability_attachments' 
        AND COLUMN_NAME = 'file_type'
    """, (db_config['database'],))
    
    result = cursor.fetchone()
    if result:
        print(f"Current file_type column type: {result[0]}")
    else:
        print("Warning: file_type column not found!")
    
    # 修改字段长度
    print("Altering file_type column to VARCHAR(200)...")
    cursor.execute("""
        ALTER TABLE vulnerability_attachments 
        MODIFY COLUMN file_type VARCHAR(200)
    """)
    
    conn.commit()
    print("✓ Migration completed successfully!")
    
    # 验证修改
    cursor.execute("""
        SELECT COLUMN_TYPE 
        FROM INFORMATION_SCHEMA.COLUMNS 
        WHERE TABLE_SCHEMA = %s 
        AND TABLE_NAME = 'vulnerability_attachments' 
        AND COLUMN_NAME = 'file_type'
    """, (db_config['database'],))
    
    result = cursor.fetchone()
    print(f"New file_type column type: {result[0]}")
    
except Exception as e:
    print(f"✗ Error: {e}")
    raise
finally:
    if 'cursor' in locals():
        cursor.close()
    if 'conn' in locals():
        conn.close()

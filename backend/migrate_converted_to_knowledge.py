#!/usr/bin/env python
"""
迁移脚本：添加 converted_to_knowledge 字段到 vulnerabilities 表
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
        AND TABLE_NAME = 'vulnerabilities' 
        AND COLUMN_NAME = 'converted_to_knowledge'
    """, (db_config['database'],))
    
    result = cursor.fetchone()
    if result:
        print("✓ Column 'converted_to_knowledge' already exists")
    else:
        # 添加字段
        print("Adding 'converted_to_knowledge' column to vulnerabilities table...")
        cursor.execute("""
            ALTER TABLE vulnerabilities 
            ADD COLUMN converted_to_knowledge BOOLEAN DEFAULT FALSE
        """)
        conn.commit()
        print("✓ Column added successfully!")
    
    # 添加索引
    cursor.execute("""
        SELECT INDEX_NAME 
        FROM INFORMATION_SCHEMA.STATISTICS 
        WHERE TABLE_SCHEMA = %s 
        AND TABLE_NAME = 'vulnerabilities' 
        AND INDEX_NAME = 'idx_converted_to_knowledge'
    """, (db_config['database'],))
    
    result = cursor.fetchone()
    if result:
        print("✓ Index 'idx_converted_to_knowledge' already exists")
    else:
        print("Adding index on 'converted_to_knowledge'...")
        cursor.execute("""
            CREATE INDEX idx_converted_to_knowledge 
            ON vulnerabilities (converted_to_knowledge)
        """)
        conn.commit()
        print("✓ Index added successfully!")
    
except Exception as e:
    print(f"✗ Error: {e}")
    raise
finally:
    if 'cursor' in locals():
        cursor.close()
    if 'conn' in locals():
        conn.close()

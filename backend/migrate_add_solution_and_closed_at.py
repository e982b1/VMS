"""
迁移脚本：确保 solution 和 closed_at 字段存在

注意：solution 和 closed_at 字段在 vulnerability.py 模型中已定义
此脚本仅用于验证表结构
"""

import sys
sys.path.insert(0, '.')

from app.database import engine, SessionLocal
from sqlalchemy import text


def migrate():
    db = SessionLocal()
    
    try:
        # 检查 solution 字段
        result = db.execute(text(
            "SHOW COLUMNS FROM vulnerabilities LIKE 'solution'"
        ))
        solution_col = result.fetchone()
        
        if solution_col:
            print('✓ solution 字段已存在')
        else:
            print('✗ solution 字段不存在，请检查模型定义')
        
        # 检查 closed_at 字段
        result = db.execute(text(
            "SHOW COLUMNS FROM vulnerabilities LIKE 'closed_at'"
        ))
        closed_at_col = result.fetchone()
        
        if closed_at_col:
            print('✓ closed_at 字段已存在')
        else:
            print('✗ closed_at 字段不存在，请检查模型定义')
        
        # 打印字段详情
        print('\n字段详情:')
        if solution_col:
            print(f'  solution: {solution_col}')
        if closed_at_col:
            print(f'  closed_at: {closed_at_col}')
        
        print('\n迁移完成！')
        
    except Exception as e:
        print(f'Error: {e}')
        db.rollback()
    finally:
        db.close()


if __name__ == '__main__':
    migrate()

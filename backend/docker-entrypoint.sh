#!/bin/bash
set -e

echo "========================================="
echo "Waiting for database to be ready..."
echo "========================================="

# 等待数据库就绪
max_attempts=30
attempt=0
while [ $attempt -lt $max_attempts ]; do
    # 尝试连接 MySQL
    if python -c "import pymysql; pymysql.connect(host='${DB_HOST:-localhost}', port=${DB_PORT:-3306}, user='${DB_USER:-root}', password='${DB_PASSWORD:-root}', database='${DB_NAME:-vms}')" 2>/dev/null; then
        echo "✓ Database is ready!"
        break
    fi
    
    attempt=$((attempt + 1))
    echo "Waiting for database... (attempt $attempt/$max_attempts)"
    sleep 2
done

if [ $attempt -eq $max_attempts ]; then
    echo "⚠ Warning: Could not connect to database after $max_attempts attempts"
    echo "Continuing anyway, application may fail to start..."
fi

echo ""
echo "========================================="
echo "Initializing database..."
echo "========================================="

# 初始化数据库
python init_db.py || echo "⚠ Warning: Database initialization failed (tables may already exist)"

# 执行数据库迁移
echo ""
echo "Running database migrations..."
python migrate_file_type.py || echo "⚠ Warning: Migration failed (column may already be updated)"
python migrate_converted_to_knowledge.py || echo "⚠ Warning: Migration failed (column may already exist)"
python migrate_knowledge_source_vuln.py || echo "⚠ Warning: Migration failed (column may already exist)"
python migrate_add_resolution.py || echo "⚠ Warning: Migration failed (column may already exist)"
python migrate_add_affected_version.py || echo "⚠ Warning: Migration failed (column may already exist)"

echo ""
echo "========================================="
echo "Starting application..."
echo "========================================="

# 执行 CMD
exec "$@"

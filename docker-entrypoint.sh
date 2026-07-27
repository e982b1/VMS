#!/bin/bash
set -e

echo "========================================="
echo "Starting nginx..."
echo "========================================="
nginx

echo ""
echo "========================================="
echo "Waiting for MySQL to be ready..."
echo "========================================="

DB_HOST="${DB_HOST:-db}"
DB_PORT="${DB_PORT:-3306}"
DB_USER="${DB_USER:-vms_user}"
DB_PASSWORD="${DB_PASSWORD:-vms_pass}"
DB_NAME="${DB_NAME:-vms}"

max_attempts=30
attempt=0
while [ $attempt -lt $max_attempts ]; do
    if python -c "
import pymysql
pymysql.connect(host='${DB_HOST}', port=${DB_PORT}, user='${DB_USER}', password='${DB_PASSWORD}', database='${DB_NAME}')
" 2>/dev/null; then
        echo "Database is ready!"
        break
    fi
    attempt=$((attempt + 1))
    echo "Waiting... (attempt $attempt/$max_attempts)"
    sleep 2
done

if [ $attempt -eq $max_attempts ]; then
    echo "WARNING: Could not connect to database after $max_attempts attempts"
fi

echo ""
echo "========================================="
echo "Initializing database..."
echo "========================================="
python init_db.py || echo "WARNING: Database initialization failed (tables may already exist)"

echo ""
echo "Running database migrations..."
python migrate_file_type.py || true
python migrate_converted_to_knowledge.py || true
python migrate_knowledge_source_vuln.py || true
python migrate_add_resolution.py || true
python migrate_add_solution_and_closed_at.py || true
python migrate_add_notification.py || true
python migrate_add_first_login.py || true

echo ""
echo "========================================="
echo "Starting VMS backend on port 8000..."
echo "========================================="
exec uvicorn app.main:app --host 0.0.0.0 --port 8000

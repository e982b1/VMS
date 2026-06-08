#!/bin/sh
set -e

echo "Initializing database..."
python3 init_db.py

echo "Starting application..."
exec uvicorn app.main:app --host 0.0.0.0 --port 8000

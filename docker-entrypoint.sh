#!/bin/sh
set -e

# Initialise DB tables on first run
python -c "from app.database import init_db; init_db(); print('DB ready')"

# Start server
exec uvicorn app.main:app --host 0.0.0.0 --port 8000

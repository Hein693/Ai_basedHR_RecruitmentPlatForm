#!/bin/sh
set -e

echo "=========================================================="
echo " Starting Nexus AI HR Recruitment and Allocation Platform"
echo "=========================================================="

# 1. Check if MySQL is configured and wait for it
if [ "$DB_TYPE" = "mysql" ] || [ "$DB_TYPE" = "auto" ]; then
    if [ -n "$MYSQL_HOST" ] && [ "$MYSQL_HOST" != "127.0.0.1" ] && [ "$MYSQL_HOST" != "localhost" ]; then
        echo "[Entrypoint] Checking MySQL readiness at ${MYSQL_HOST}:${MYSQL_PORT:-3306}..."
        python - << 'EOF'
import os, sys, time, pymysql

host = os.getenv("MYSQL_HOST", "db")
port = int(os.getenv("MYSQL_PORT", 3306))
user = os.getenv("MYSQL_USER", "root")
password = os.getenv("MYSQL_PASSWORD", "")
database = os.getenv("MYSQL_DB", "hr_recruitment_db")
db_type = os.getenv("DB_TYPE", "auto")

max_retries = 30
connected = False
for i in range(1, max_retries + 1):
    try:
        conn = pymysql.connect(
            host=host, port=port, user=user, password=password, database=database, connect_timeout=3
        )
        conn.close()
        print(f"[Entrypoint] Connected to MySQL database '{database}' on {host}:{port}")
        connected = True
        break
    except Exception as e:
        print(f"[Entrypoint] Retry {i}/{max_retries}: Waiting for MySQL ({e})...")
        time.sleep(2)

if not connected:
    if db_type == "mysql":
        print("[Entrypoint] FATAL: Could not connect to MySQL database.")
        sys.exit(1)
    else:
        print("[Entrypoint] WARNING: MySQL connection timed out. Falling back to SQLite.")
EOF
    fi
fi

# 2. Database Initialization and Seeding
if [ "$SEED_DB" = "true" ] || [ "$SEED_DB" = "1" ]; then
    echo "[Entrypoint] Initializing database and seeding default datasets..."
    python seed_data.py || echo "[Entrypoint] Seeding complete."
else
    echo "[Entrypoint] Verifying database schema..."
    python db.py || echo "[Entrypoint] Schema verified."
fi

# 3. If custom command passed, execute it
if [ "$#" -gt 0 ]; then
    echo "[Entrypoint] Running custom command: $@"
    exec "$@"
fi

# 4. Start Application
PORT=${PORT:-5000}
if [ "$FLASK_ENV" = "development" ] || [ "$DEBUG" = "true" ]; then
    echo "[Entrypoint] Starting application in development mode on port $PORT..."
    exec python app.py
else
    WORKERS=${GUNICORN_WORKERS:-2}
    THREADS=${GUNICORN_THREADS:-4}
    TIMEOUT=${GUNICORN_TIMEOUT:-120}
    echo "[Entrypoint] Starting production Gunicorn server (workers: $WORKERS, threads: $THREADS, port: $PORT)..."
    exec gunicorn --bind "0.0.0.0:${PORT}" \
                  --workers "$WORKERS" \
                  --threads "$THREADS" \
                  --timeout "$TIMEOUT" \
                  --access-logfile - \
                  --error-logfile - \
                  app:app
fi

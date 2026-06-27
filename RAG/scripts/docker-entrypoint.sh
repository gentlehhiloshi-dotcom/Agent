#!/bin/sh
set -e

echo "Waiting for MySQL at ${MYSQL_HOST:-mysql}:${MYSQL_PORT:-3306}..."
python << 'PY'
import os
import sys
import time

import pymysql

host = os.getenv("MYSQL_HOST", "mysql")
port = int(os.getenv("MYSQL_PORT", "3306"))
user = os.getenv("MYSQL_USER", "root")
password = os.getenv("MYSQL_PASSWORD", "")
database = os.getenv("MYSQL_DATABASE", "rag_chat")

for i in range(60):
    try:
        conn = pymysql.connect(
            host=host,
            port=port,
            user=user,
            password=password,
            database=database,
            charset="utf8mb4",
        )
        conn.close()
        print("MySQL is ready.")
        sys.exit(0)
    except Exception as exc:
        print(f"MySQL not ready ({i + 1}/60): {exc}")
        time.sleep(2)

print("MySQL connection timeout.")
sys.exit(1)
PY

mkdir -p uploads data/chroma logs
exec "$@"

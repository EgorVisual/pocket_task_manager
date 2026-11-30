#!/usr/bin/env sh
set -e
cd /app/app
alembic upgrade head
exec python main.py

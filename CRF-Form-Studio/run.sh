#!/usr/bin/env bash
# 一键启动：确保 MongoDB 已在本机 27017 运行
set -e
cd "$(dirname "$0")"
python3 scripts/seed_data.py
python3 -m uvicorn app.main:app --host 127.0.0.1 --port 8000

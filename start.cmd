@echo off
cd /d "%~dp0"
if not exist node_modules\three call npm ci --omit=dev
if not exist node_modules\three exit /b 1
python serve.py

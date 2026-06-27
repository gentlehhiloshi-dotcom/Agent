@echo off
REM 本地 Chroma Server（不用 Docker 时用此脚本；端口须与 RAG API :8001 错开）
cd /d "%~dp0.."

if not exist "data\chroma" mkdir "data\chroma"

echo Chroma Server: http://127.0.0.1:8002
echo Persist dir:   %CD%\data\chroma
echo RAG API:       http://127.0.0.1:8001  （另开终端启动，勿占用 8002）
echo.
echo 请保持此窗口运行，另开终端启动 RAG API 与 Celery。
echo.

chroma run --path data/chroma --host 127.0.0.1 --port 8002

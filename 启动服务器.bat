@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo 880模拟卷生成器 — 启动中...
echo.
python server.py 8080
pause

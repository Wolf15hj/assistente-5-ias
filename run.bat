@echo off
REM Rodar localmente no Windows
cd /d %~dp0
python -m backend.app
pause

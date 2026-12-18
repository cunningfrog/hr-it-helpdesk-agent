@echo off
cd /d "%~dp0"
docker compose --profile local down
echo Stopped. Your data and downloaded models are kept for next time.
pause

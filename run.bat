@echo off
REM One-click start for Windows. Needs Docker Desktop installed and running.
cd /d "%~dp0"

where docker >nul 2>nul
if errorlevel 1 (
  echo Docker Desktop is not installed. Install it from https://www.docker.com/products/docker-desktop/ and run this file again.
  pause
  exit /b 1
)

docker info >nul 2>nul
if errorlevel 1 (
  echo Docker Desktop is not running. Open Docker Desktop, wait until it says "Engine running", then run this file again.
  pause
  exit /b 1
)

if not exist .env (
  copy .env.example .env >nul
  echo Created .env from .env.example ^(local models, no API key needed^).
)

echo.
echo Starting the helpdesk. The first run downloads the AI models and can take 10 to 30 minutes.
echo.
docker compose --profile local up --build -d
if errorlevel 1 (
  echo.
  echo Something went wrong while starting. Copy the messages above and send them to Claude.
  pause
  exit /b 1
)

echo.
echo Waiting for the app to be ready. To watch progress, open another window and run:  docker compose logs -f app
:wait
curl -s -o nul http://localhost:8000/health
if errorlevel 1 (
  timeout /t 15 /nobreak >nul
  echo   still starting...
  goto wait
)

echo.
echo The helpdesk is running at http://localhost:8000
start "" http://localhost:8000
echo To stop it later, run stop.bat
pause

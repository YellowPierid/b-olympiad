@echo off
echo [INFO] Setting up Phylogeny Blindspot Weaver...
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH
    pause
    exit /b 1
)

REM Check if PostgreSQL is installed
psql --version >nul 2>&1
if errorlevel 1 (
    echo [WARN] PostgreSQL not found in PATH. Please ensure PostgreSQL is installed.
    echo        Download from: https://www.postgresql.org/download/windows/
    pause
)

REM Create virtual environment
if not exist venv (
    echo [INFO] Creating virtual environment...
    python -m venv venv
)

REM Activate virtual environment
call venv\Scripts\activate.bat

REM Install dependencies
echo [INFO] Installing dependencies...
pip install -r requirements.txt

REM Create .env file if it doesn't exist
if not exist .env (
    echo [INFO] Creating .env file from template...
    copy .env.example .env
    echo [WARN] Please edit .env and add your OPENROUTER_API_KEY
)

REM Create database
echo [INFO] Creating database...
psql -U postgres -c "CREATE DATABASE phylogeny_weaver;" 2>nul
if errorlevel 1 (
    echo [WARN] Database may already exist or PostgreSQL connection failed
)

REM Initialize database migrations
if not exist migrations (
    echo [INFO] Initializing database migrations...
    flask db init
)

REM Run migrations
echo [INFO] Running database migrations...
flask db migrate -m "Initial schema"
flask db upgrade

REM Create admin accounts
echo [INFO] Creating default accounts...
python create_admin.py

echo.
echo [SUCCESS] Setup complete
echo.
echo To start the application:
echo   1. Edit .env and add your OPENROUTER_API_KEY
echo   2. Run: venv\Scripts\activate.bat
echo   3. Run: flask run
echo   4. Open: http://localhost:5000
echo.
pause

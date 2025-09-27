@echo off
REM Expense Tracker Setup Script for Windows
REM This script helps set up the Expense Tracker application

setlocal enabledelayedexpansion

REM Function to print colored output
:print_info
echo [INFO] %~1
goto :eof

:print_warning
echo [WARNING] %~1
goto :eof

:print_error
echo [ERROR] %~1
goto :eof

REM Get the script directory and change to project directory
set SCRIPT_DIR=%~dp0
set PROJECT_DIR=%SCRIPT_DIR%..
cd /d %PROJECT_DIR%

call :print_info "Working directory: %CD%"

REM Check if Docker is installed
set DOCKER_FOUND=0
where docker >nul 2>&1
if %errorlevel% equ 0 (
    set DOCKER_FOUND=1
    call :print_info "Found Docker in PATH"
) else (
    REM Check if Docker is installed in the default location
    if exist "C:\Program Files\Docker\Docker\resources\bin\docker.exe" (
        set DOCKER_FOUND=1
        set DOCKER_PATH="C:\Program Files\Docker\Docker\resources\bin\docker.exe"
        call :print_info "Found Docker at: C:\Program Files\Docker\Docker\resources\bin\docker.exe"
    )
)

if %DOCKER_FOUND% equ 0 (
    call :print_error "Docker is not installed or not in PATH. Please install Docker and try again."
    exit /b 1
)

REM Check if Docker Compose is installed
set COMPOSE_FOUND=0
where docker-compose >nul 2>&1
if %errorlevel% equ 0 (
    set COMPOSE_FOUND=1
    call :print_info "Found Docker Compose in PATH"
) else (
    REM Check if Docker Compose is installed in the default location
    if exist "C:\Program Files\Docker\Docker\resources\bin\docker-compose.exe" (
        set COMPOSE_FOUND=1
        set COMPOSE_PATH="C:\Program Files\Docker\Docker\resources\bin\docker-compose.exe"
        call :print_info "Found Docker Compose at: C:\Program Files\Docker\Docker\resources\bin\docker-compose.exe"
    )
)

if %COMPOSE_FOUND% equ 0 (
    call :print_error "Docker Compose is not installed or not in PATH. Please install Docker Compose and try again."
    exit /b 1
)

REM Check if MySQL is installed and accessible
set MYSQL_FOUND=0
where mysql >nul 2>&1
if %errorlevel% equ 0 (
    set MYSQL_FOUND=1
    call :print_info "Found MySQL in PATH"
) else (
    REM Check if MySQL is installed in the default location
    if exist "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" (
        set MYSQL_FOUND=1
        set MYSQL_PATH="C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe"
        call :print_info "Found MySQL at: C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe"
    )
)

if %MYSQL_FOUND% equ 0 (
    call :print_error "MySQL is not installed or not in PATH. Please install MySQL and try again."
    exit /b 1
)

call :print_info "Setting up Expense Tracker application..."

REM Create .env file if it doesn't exist
if not exist .env (
    call :print_info "Creating .env file from template..."
    copy .env.example .env >nul
    
    REM Generate a random secret key
    for /f "delims=" %%a in ('powershell -Command "[Convert]::ToBase64String([System.Text.Encoding]::UTF8.GetBytes((New-Guid).ToString()))"') do (
        set SECRET_KEY=%%a
    )
    
    REM Replace the placeholder secret key
    powershell -Command "(Get-Content .env) -replace 'your_secret_key_here', '!SECRET_KEY!' | Set-Content .env"
    
    call :print_info ".env file created successfully."
) else (
    call :print_warning ".env file already exists. Skipping creation."
)

REM Initialize the local MySQL database
call :print_info "Initializing the local MySQL database..."
if defined MYSQL_PATH (
    %MYSQL_PATH% -h localhost -u root -pRoot@123 < scripts\init.sql
) else (
    mysql -h localhost -u root -pRoot@123 < scripts\init.sql
)

REM Start the application
call :print_info "Starting the application with Docker Compose..."
if defined COMPOSE_PATH (
    %COMPOSE_PATH% up -d
) else (
    docker-compose up -d
)

REM Wait for the backend to be ready
call :print_info "Waiting for the backend to be ready..."
timeout /t 10 /nobreak >nul

REM Run database migrations
call :print_info "Running database migrations..."
if defined COMPOSE_PATH (
    %COMPOSE_PATH% exec backend alembic upgrade head
) else (
    docker-compose exec backend alembic upgrade head
)

REM Seed the database with demo data
call :print_info "Seeding the database with demo data..."
if defined COMPOSE_PATH (
    %COMPOSE_PATH% exec backend python scripts\seed_demo_data.py
) else (
    docker-compose exec backend python scripts\seed_demo_data.py
)

call :print_info "Setup completed successfully!"
call :print_info "You can now access the application at:"
call :print_info "- Frontend: http://localhost:3000"
call :print_info "- Backend API: http://localhost:8001"
call :print_info "- API Documentation: http://localhost:8001/docs"
echo.
call :print_info "Demo credentials:"
call :print_info "- Email: demo@example.com"
call :print_info "- Password: password"

pause
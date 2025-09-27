#!/bin/bash

# Expense Tracker Setup Script
# This script helps set up the Expense Tracker application

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Get the script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

# Change to project directory
cd "$PROJECT_DIR"

print_status "Working directory: $(pwd)"

# Check if Docker is installed
DOCKER_CMD=""
if command -v docker &> /dev/null; then
    DOCKER_CMD="docker"
elif [ -f "/usr/bin/docker" ]; then
    DOCKER_CMD="/usr/bin/docker"
elif [ -f "/mnt/c/Program Files/Docker/Docker/resources/bin/docker.exe" ]; then
    DOCKER_CMD="/mnt/c/Program Files/Docker/Docker/resources/bin/docker.exe"
elif [ -f "/mnt/c/Program Files/Docker/Docker/resources/bin/docker" ]; then
    DOCKER_CMD="/mnt/c/Program Files/Docker/Docker/resources/bin/docker"
fi

if [ -z "$DOCKER_CMD" ]; then
    print_error "Docker is not installed. Please install Docker and try again."
    exit 1
fi

print_status "Found Docker at: $DOCKER_CMD"

# Check if Docker Compose is installed
COMPOSE_CMD=""
if command -v docker-compose &> /dev/null; then
    COMPOSE_CMD="docker-compose"
elif [ -f "/usr/bin/docker-compose" ]; then
    COMPOSE_CMD="/usr/bin/docker-compose"
elif [ -f "/mnt/c/Program Files/Docker/Docker/resources/bin/docker-compose.exe" ]; then
    COMPOSE_CMD="/mnt/c/Program Files/Docker/Docker/resources/bin/docker-compose.exe"
elif [ -f "/mnt/c/Program Files/Docker/Docker/resources/bin/docker-compose" ]; then
    COMPOSE_CMD="/mnt/c/Program Files/Docker/Docker/resources/bin/docker-compose"
fi

if [ -z "$COMPOSE_CMD" ]; then
    print_error "Docker Compose is not installed. Please install Docker Compose and try again."
    exit 1
fi

print_status "Found Docker Compose at: $COMPOSE_CMD"

# Check if MySQL is installed and accessible
MYSQL_CMD=""
if command -v mysql &> /dev/null; then
    MYSQL_CMD="mysql"
elif [ -f "/usr/bin/mysql" ]; then
    MYSQL_CMD="/usr/bin/mysql"
elif [ -f "/mnt/c/Program Files/MySQL/MySQL Server 8.0/bin/mysql.exe" ]; then
    MYSQL_CMD="/mnt/c/Program Files/MySQL/MySQL Server 8.0/bin/mysql.exe"
elif [ -f "/mnt/c/Program Files/MySQL/MySQL Server 8.0/bin/mysql" ]; then
    MYSQL_CMD="/mnt/c/Program Files/MySQL/MySQL Server 8.0/bin/mysql"
fi

if [ -z "$MYSQL_CMD" ]; then
    print_error "MySQL is not installed. Please install MySQL and try again."
    exit 1
fi

print_status "Found MySQL at: $MYSQL_CMD"

print_status "Setting up Expense Tracker application..."

# Create .env file if it doesn't exist
if [ ! -f .env ]; then
    print_status "Creating .env file from template..."
    cp .env.example .env
    
    # Generate a random secret key
    SECRET_KEY=$(openssl rand -hex 32)
    sed -i "s/your_secret_key_here/$SECRET_KEY/g" .env
    
    print_status ".env file created successfully."
else
    print_warning ".env file already exists. Skipping creation."
fi

# Initialize the local MySQL database
print_status "Initializing the local MySQL database..."
"$MYSQL_CMD" -h 127.0.0.1 -u root -p Root@123 < scripts/init.sql

# Start the application
print_status "Starting the application with Docker Compose..."
"$COMPOSE_CMD" up -d

# Wait for the backend to be ready
print_status "Waiting for the backend to be ready..."
sleep 10

# Run database migrations
print_status "Running database migrations..."
"$COMPOSE_CMD" exec backend alembic upgrade head

# Seed the database with demo data
print_status "Seeding the database with demo data..."
"$COMPOSE_CMD" exec backend python scripts/seed_demo_data.py

print_status "Setup completed successfully!"
print_status "You can now access the application at:"
print_status "- Frontend: http://localhost:3000"
print_status "- Backend API: http://localhost:8001"
print_status "- API Documentation: http://localhost:8001/docs"
print_status ""
print_status "Demo credentials:"
print_status "- Email: demo@example.com"
print_status "- Password: password"
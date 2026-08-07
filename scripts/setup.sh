#!/bin/bash
# AEGIS Quick Setup Script
# Initializes the virtual environment, installs backend dependencies, and sets up the frontend.

set -e

echo "=== AEGIS Initialization & Setup ==="

# 1. Backend setup
echo "Configuring Python virtual environment..."
cd backend
python3 -m venv venv
source venv/bin/activate

echo "Installing backend dependencies..."
pip install --upgrade pip
pip install -r requirements.txt -r requirements-dev.txt

if [ ! -f .env ]; then
  echo "Creating default backend .env file..."
  cp .env.example .env
fi

cd ..

# 2. Frontend setup
echo "Installing frontend node packages..."
cd frontend
if command -v npm &> /dev/null
then
    npm install
else
    echo "Warning: npm is not installed. Please install Node.js and run npm install manually inside frontend/."
fi
cd ..

echo "=== Setup Complete ==="
echo "To run the backend: cd backend && source venv/bin/activate && uvicorn app.main:app --reload"
echo "To run the collector: cd collector && python collector.py"
echo "To run the frontend: cd frontend && npm run dev"

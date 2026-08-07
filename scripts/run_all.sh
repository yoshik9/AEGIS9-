#!/bin/bash
# AEGIS Run All Script
# Starts Backend API server, Standalone Collector, and Frontend Client concurrently.

set -e

# Trap exit signals to terminate all child processes
trap 'kill $(jobs -p)' EXIT

echo "Starting Backend API Server..."
cd backend
source venv/bin/activate
uvicorn app.main:app --port 8000 &
cd ..

sleep 2

echo "Starting Standalone Collector..."
cd collector
python collector.py &
cd ..

sleep 1

echo "Starting Frontend Development Server..."
cd frontend
npm run dev &
cd ..

# Wait for background jobs to finish (which they won't unless cancelled)
wait

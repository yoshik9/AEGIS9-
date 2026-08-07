# AEGIS System Setup Guide
=========================

This document outlines the step-by-step setup procedure to initialize and execute the AEGIS stack locally.

## 1. Prerequisites
- **Python**: v3.12+
- **Node.js**: v18+ (with npm)
- **PostgreSQL**: Local running instance or Docker container

## 2. Backend Setup
1. Navigate to the backend directory:
   ```bash
   cd backend
   ```
2. Create and activate a Python virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```
3. Install the dependencies:
   ```bash
   pip install -r requirements.txt -r requirements-dev.txt
   ```
4. Copy the environment variables template and configure your parameters:
   ```bash
   cp .env.example .env
   ```
5. Spin up PostgreSQL database and update your `DATABASE_URL` settings in `.env`.
6. Start the FastAPI development server:
   ```bash
   uvicorn app.main:app --reload --port 8000
   ```
7. Verify backend server viability:
   - Access Swagger API UI at [http://localhost:8000/docs](http://localhost:8000/docs)
   - Inspect JSON Health route directly: [http://localhost:8000/api/v1/health](http://localhost:8000/api/v1/health)

## 3. Standalone Collector Setup
1. Activate the Python virtual environment (if not already done).
2. The collector runs as a separate process:
   ```bash
   python -m collector.collector
   ```
3. Set configuration variables via environment variables, for example:
   ```bash
   COLLECTOR_INTERVAL=5 COLLECTOR_API_URL="http://localhost:8000/api/v1/telemetry/ingest" python -m collector.collector
   ```

## 4. Frontend Setup
1. Navigate to the frontend directory:
   ```bash
   cd frontend
   ```
2. Install packages:
   ```bash
   npm install
   ```
3. Start the local Vite React development server:
   ```bash
   npm run dev
   ```
4. Open the dashboard app at [http://localhost:5173](http://localhost:5173)

## 5. Docker Integration
To spin up all services together (Database, Backend, Frontend, and Collector):
```bash
docker-compose up --build
```

# AI Log Analyzer - Backend

FastAPI backend for the AI Log Analyzer application.

## Setup

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Set up environment variables:
```bash
cp env.example .env
# Edit .env and add your OpenAI API key
```

3. Run the application:
```bash
uvicorn main:app --reload
```

The API will be available at http://localhost:8000

## API Endpoints

- `POST /ingest` - Ingest log lines
- `GET /logs` - Retrieve logs with optional filtering
- `POST /analyze` - Analyze logs using AI
- `POST /agent/run` - Run AI agents for specific tasks
- `GET /health` - Health check

## Database

Uses SQLite for local storage. The database file (`logs.db`) will be created automatically on first run.

## Features

- Log ingestion and parsing (JSON or raw text)
- AI-powered log analysis using OpenAI GPT-4
- Agent-based analysis (anomaly detection, summarization, recommendations)
- SQLite storage for logs
- CORS enabled for frontend integration

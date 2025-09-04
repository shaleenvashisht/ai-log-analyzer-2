# AI Log Analyzer

A local web application for AI-powered log analysis and monitoring, built with Next.js frontend and FastAPI backend.

## Features

- **Log Ingestion & Parsing**: Accept logs in JSON or raw text format
- **AI-Powered Analysis**: Use OpenAI GPT-4 to analyze logs and answer questions
- **Agentic AI**: Specialized agents for anomaly detection, summarization, and recommendations
- **Real-time Dashboard**: Live log feed with filtering and timeline view
- **Local Storage**: SQLite database for easy local deployment

## Project Structure

```
AI Log Analyzer/
├── backend/                 # FastAPI backend
│   ├── main.py            # Main FastAPI application
│   ├── requirements.txt   # Python dependencies
│   ├── env.example        # Environment variables template
│   └── README.md          # Backend setup instructions
├── frontend/               # Next.js frontend
│   ├── app/               # Next.js app directory
│   ├── package.json       # Node.js dependencies
│   ├── tailwind.config.js # Tailwind CSS configuration
│   └── tsconfig.json      # TypeScript configuration
└── README.md              # This file
```

## Quick Start

### 1. Backend Setup

```bash
cd backend

# Install Python dependencies
pip install -r requirements.txt

# Set up environment variables
cp env.example .env
# Edit .env and add your OpenAI API key

# Run the backend
uvicorn main:app --reload
```

The backend will be available at http://localhost:8001

### 2. Frontend Setup

```bash
cd frontend

# Install Node.js dependencies
npm install

# Run the development server
npm run dev
```

The frontend will be available at http://localhost:3001

## Usage

### Log Ingestion

1. **JSON Format**: Send structured logs with fields like `timestamp`, `service`, `event`, `severity`, and `message`
2. **Raw Text**: Paste log lines in the format: `timestamp service severity event message`

### AI Analysis

- **Chat with Logs**: Ask natural language questions about your logs
- **Agent Tasks**:
  - **Detect Anomalies**: Identify unusual patterns or errors
  - **Summarize Events**: Get a timeline summary of key events
  - **Get Recommendations**: Receive actionable suggestions

### API Endpoints

- `POST /ingest` - Ingest log lines
- `GET /logs` - Retrieve logs with filtering
- `POST /analyze` - AI-powered log analysis
- `POST /agent/run` - Run specialized AI agents
- `GET /health` - Health check

## Configuration

### OpenAI API Key

You'll need an OpenAI API key to use the AI features:

1. Get your API key from [OpenAI Platform](https://platform.openai.com/api-keys)
2. Add it to `backend/.env`:
   ```
   OPENAI_API_KEY=your_api_key_here
   ```

### Database

The application uses SQLite for local storage. The database file (`logs.db`) is created automatically in the backend directory.

## Development

### Backend Development

- FastAPI with automatic API documentation at http://localhost:8001/docs
- SQLAlchemy ORM with SQLite
- Pydantic models for data validation
- CORS enabled for frontend integration

### Frontend Development

- Next.js 14 with App Router
- TypeScript for type safety
- Tailwind CSS for styling
- React Query for data fetching and caching
- Lucide React for icons

## Troubleshooting

### Common Issues

1. **CORS Errors**: Ensure the backend is running on port 8000 and frontend on port 3000
2. **OpenAI API Errors**: Check your API key and billing status
3. **Database Issues**: Delete `backend/logs.db` to reset the database

### Logs

- Backend logs are displayed in the terminal running `uvicorn`
- Frontend logs are available in the browser console

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test both backend and frontend
5. Submit a pull request

## License

This project is open source and available under the MIT License.

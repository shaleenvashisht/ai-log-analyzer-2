from fastapi import FastAPI, HTTPException, Depends, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import create_engine, Column, String, DateTime, Text, Integer
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.sql import text
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
import openai
import os
from datetime import datetime
import json
import pandas as pd
import io
from dotenv import load_dotenv
from ai_agent import AnomalyDetectionAgent

# Load environment variables
load_dotenv()

# OpenAI API key is automatically loaded from environment variables

app = FastAPI(title="AI Log Analyzer", version="1.0.0")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3001"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Database setup
SQLALCHEMY_DATABASE_URL = "sqlite:///./logs.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Database model
class LogEntry(Base):
    __tablename__ = "logs"

    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, index=True)
    service = Column(String, index=True)
    event = Column(String, index=True)
    severity = Column(String, index=True)
    message = Column(Text)
    raw_log = Column(Text)
    external_order_id = Column(String, index=True, nullable=True)
    trace_id = Column(String, index=True, nullable=True)
    span_id = Column(String, index=True, nullable=True)
    host = Column(String, index=True, nullable=True)
    stage = Column(String, index=True, nullable=True)
    mdc = Column(Text, nullable=True)

# Create tables
Base.metadata.create_all(bind=engine)

# Initialize AI Agent
ai_agent = AnomalyDetectionAgent(model_dir="./models")

# Pydantic models
class LogEntryResponse(BaseModel):
    id: int
    timestamp: datetime
    service: str
    event: str
    severity: str
    message: str
    raw_log: str
    external_order_id: Optional[str] = None
    trace_id: Optional[str] = None
    span_id: Optional[str] = None
    host: Optional[str] = None
    stage: Optional[str] = None
    mdc: Optional[str] = None

class AnalysisRequest(BaseModel):
    query: str
    time_range: Optional[str] = "24h"

class AgentRequest(BaseModel):
    task: str
    parameters: Optional[Dict[str, Any]] = {}

class TrainingResponse(BaseModel):
    success: bool
    message: str
    model_type: str
    training_samples: int
    feature_count: int
    selected_model: str

class AnomalyDetectionRequest(BaseModel):
    data_file: str

class AnomalyDetectionResponse(BaseModel):
    total_samples: int
    anomalies_detected: int
    anomaly_percentage: float
    model_type: str
    anomalous_orders: Optional[List[str]] = None
    predictions: List[int]
    scores: List[float]

# Dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Helper function to parse log line
def parse_log_line(log_line: str) -> Dict[str, Any]:
    try:
        # Try to parse as JSON first
        log_data = json.loads(log_line)
        return {
            "timestamp": datetime.fromisoformat(log_data.get("timestamp", datetime.now().isoformat())),
            "service": log_data.get("service", "unknown"),
            "event": log_data.get("event", "log"),
            "severity": log_data.get("severity", "info"),
            "message": log_data.get("message", log_line),
            "raw_log": log_line,
            "external_order_id": log_data.get("external_order_id", log_data.get("ExternalOrderId", None))
        }
    except json.JSONDecodeError:
        # Fallback to raw text parsing
        parts = log_line.split(" ", 4)
        if len(parts) >= 5:
            try:
                timestamp = datetime.fromisoformat(parts[0])
                service = parts[1]
                severity = parts[2]
                event = parts[3]
                message = parts[4]
            except:
                timestamp = datetime.now()
                service = "unknown"
                severity = "info"
                event = "log"
                message = log_line
        else:
            timestamp = datetime.now()
            service = "unknown"
            severity = "info"
            event = "log"
            message = log_line
        
        return {
            "timestamp": timestamp,
            "service": service,
            "event": event,
            "severity": severity,
            "message": message,
            "raw_log": log_line,
            "external_order_id": None
        }

@app.post("/upload", response_model=List[LogEntryResponse])
async def upload_dataset(file: UploadFile = File(...), db: Session = Depends(get_db)):
    """Upload Excel or CSV dataset and convert to logs"""
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")
    
    # Check file extension
    file_extension = file.filename.lower().split('.')[-1]
    if file_extension not in ['xlsx', 'csv']:
        raise HTTPException(status_code=400, detail="Only Excel (.xlsx) and CSV (.csv) files are supported")
    
    try:
        # Read file content
        content = await file.read()

        # Limit file size (10MB)
        if len(content) > 10 * 1024 * 1024:
            raise HTTPException(status_code=400, detail="File too large. Maximum size is 10MB")

        # Parse based on file type
        if file_extension == 'xlsx':
            df = pd.read_excel(io.BytesIO(content))
        else:  # csv
            df = pd.read_csv(io.BytesIO(content))

        # Limit number of rows to prevent memory issues
        if len(df) > 10000:
            raise HTTPException(status_code=400, detail="Too many rows. Maximum 10,000 rows allowed")
        
        # Convert DataFrame to log entries
        ingested_logs = []
        for index, row in df.iterrows():
            # Extract all fields from CSV
            timestamp = row.get('timestamp', row.get('date', row.get('time', datetime.now().isoformat())))
            service = row.get('service', row.get('source', row.get('host', 'dataset')))
            event = row.get('event', row.get('action', 'data_entry'))
            severity = row.get('severity', row.get('level', 'info'))
            message = row.get('message', row.get('description', str(row.to_dict())))
            external_order_id = row.get('ExternalOrderId', row.get('external_order_id', None))
            trace_id = row.get('trace_id', None)
            span_id = row.get('span_id', None)
            host = row.get('host', None)
            stage = row.get('stage', None)
            mdc = row.get('mdc', None)

            # Convert timestamp if it's a string
            if isinstance(timestamp, str):
                try:
                    timestamp = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
                except:
                    timestamp = datetime.now()

            # Create log entry
            log_data = {
                "timestamp": timestamp,
                "service": str(service),
                "event": str(event),
                "severity": str(severity).lower(),
                "message": str(message),
                "raw_log": str(row.to_dict()),
                "external_order_id": str(external_order_id) if external_order_id else None,
                "trace_id": str(trace_id) if trace_id else None,
                "span_id": str(span_id) if span_id else None,
                "host": str(host) if host else None,
                "stage": str(stage) if stage else None,
                "mdc": str(mdc) if mdc else None
            }
            
            db_log = LogEntry(**log_data)
            db.add(db_log)
            ingested_logs.append(db_log)
        
        db.commit()
        
        # Refresh to get IDs
        for log in ingested_logs:
            db.refresh(log)
        
        return ingested_logs
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing file: {str(e)}")

@app.get("/logs", response_model=List[LogEntryResponse])
async def get_logs(
    service: Optional[str] = None,
    severity: Optional[str] = None,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """Get logs with optional filtering"""
    query = db.query(LogEntry)
    
    if service:
        query = query.filter(LogEntry.service == service)
    if severity:
        query = query.filter(LogEntry.severity == severity)
    
    logs = query.order_by(LogEntry.timestamp.desc()).limit(limit).all()
    return logs

@app.post("/analyze")
async def analyze_logs(request: AnalysisRequest, db: Session = Depends(get_db)):
    """Analyze logs using OpenAI GPT-4"""
    # Check if OpenAI API key is configured
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise HTTPException(status_code=500, detail="OpenAI API key not configured")
    
    # Get recent logs (reduced to 10 to avoid token limits)
    logs = db.query(LogEntry).order_by(LogEntry.timestamp.desc()).limit(10).all()
    
    if not logs:
        return {"analysis": "No logs found to analyze"}
    
    # Prepare log context (truncated to avoid token limits)
    log_context = "\n".join([
        f"[{log.timestamp}] {log.service} {log.severity.upper()}: {log.message[:200]}{'...' if len(log.message) > 200 else ''}"
        for log in logs
    ])
    
    try:
        try:
            client = openai.OpenAI()
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {
                        "role": "system",
                        "content": "You are a log analysis expert. Analyze the provided logs and answer the user's query in a clear, actionable way."
                    },
                    {
                        "role": "user",
                        "content": f"Logs:\n{log_context}\n\nQuery: {request.query}"
                    }
                ],
                max_tokens=300
            )
        except Exception as e:
            error_msg = str(e)
            if "quota" in error_msg.lower() or "billing" in error_msg.lower():
                return {"analysis": "Insufficient quota or billing issue. Please check your OpenAI account billing."}
            elif "rate limit" in error_msg.lower():
                return {"analysis": "Rate limit exceeded. Please try again later."}
            else:
                return {"analysis": f"OpenAI API error: {error_msg}"}
        
        return {"analysis": response.choices[0].message.content}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"OpenAI API error: {str(e)}")

@app.post("/agent/run")
async def run_agent(request: AgentRequest, db: Session = Depends(get_db)):
    """Run AI agents for different tasks"""
    # Check if OpenAI API key is configured
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise HTTPException(status_code=500, detail="OpenAI API key not configured")
    
    # Get recent logs (reduced to 10 to avoid token limits)
    logs = db.query(LogEntry).order_by(LogEntry.timestamp.desc()).limit(10).all()
    
    if not logs:
        return {"result": "No logs found to analyze"}
    
    # Prepare log context (truncated to avoid token limits)
    log_context = "\n".join([
        f"[{log.timestamp}] {log.service} {log.severity.upper()}: {log.message[:200]}{'...' if len(log.message) > 200 else ''}"
        for log in logs
    ])
    
    # Define agent prompts
    agent_prompts = {
        "detect_anomalies": {
            "system": "You are an anomaly detection agent. Analyze the logs and identify any unusual patterns, errors, or suspicious activities.",
            "task": "Detect any anomalies in the provided logs and explain what seems unusual."
        },
        "summarize": {
            "system": "You are a summarization agent. Create a concise summary of the key events and timeline from the logs.",
            "task": "Provide a brief summary of the main events and timeline from these logs."
        },
        "recommend": {
            "system": "You are a recommendation agent. Based on the logs, suggest actionable next steps for the operations team.",
            "task": "Based on these logs, what actions would you recommend for the operations team?"
        }
    }
    
    if request.task not in agent_prompts:
        raise HTTPException(status_code=400, detail=f"Unknown task: {request.task}")
    
    prompt = agent_prompts[request.task]
    
    try:
        try:
            client = openai.OpenAI()
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {
                        "role": "system",
                        "content": prompt["system"]
                    },
                    {
                        "role": "user",
                        "content": f"Logs:\n{log_context}\n\n{prompt['task']}"
                }
                ],
                max_tokens=300
            )
        except Exception as e:
            error_msg = str(e)
            if "quota" in error_msg.lower() or "billing" in error_msg.lower():
                return {"task": request.task, "result": "Insufficient quota or billing issue. Please check your OpenAI account billing.", "parameters": request.parameters}
            elif "rate limit" in error_msg.lower():
                return {"task": request.task, "result": "Rate limit exceeded. Please try again later.", "parameters": request.parameters}
            else:
                return {"task": request.task, "result": f"OpenAI API error: {error_msg}", "parameters": request.parameters}
        
        return {
            "task": request.task,
            "result": response.choices[0].message.content,
            "parameters": request.parameters
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"OpenAI API error: {str(e)}")

# AI Agent Endpoints
@app.post("/ai/train", response_model=TrainingResponse)
async def train_anomaly_model():
    """
    Train the AI Agent using the provided training datasets
    """
    try:
        # Check if training files exist
        training_files = {
            'statistical': './statistical_features.csv',
            'supervised': './supervised_features.csv',
            'unsupervised': './unsupervised_features.csv'
        }

        for file_type, filepath in training_files.items():
            if not os.path.exists(filepath):
                raise HTTPException(
                    status_code=400,
                    detail=f"Training file not found: {filepath}. Please ensure {file_type}_features.csv exists."
                )

        # Train the model
        results = ai_agent.train_from_files(
            training_files['statistical'],
            training_files['supervised'],
            training_files['unsupervised']
        )

        # Save the trained model
        model_path = os.path.join(ai_agent.model_dir, f"anomaly_model_{ai_agent.model_type}.pkl")
        ai_agent.save_model(model_path)

        return TrainingResponse(
            success=True,
            message=f"Successfully trained {ai_agent.model_type} model for anomaly detection",
            model_type=ai_agent.model_type,
            training_samples=results['training_samples'],
            feature_count=results['feature_count'],
            selected_model=results['selected_model']
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Training failed: {str(e)}")

@app.post("/ai/detect", response_model=AnomalyDetectionResponse)
async def detect_anomalies(request: AnomalyDetectionRequest):
    """
    Detect anomalies in uploaded data using the trained AI Agent
    """
    try:
        if ai_agent.current_model is None:
            raise HTTPException(
                status_code=400,
                detail="No trained model available. Please train the model first using /ai/train"
            )

        if not os.path.exists(request.data_file):
            raise HTTPException(
                status_code=400,
                detail=f"Data file not found: {request.data_file}"
            )

        # Detect anomalies
        results = ai_agent.detect_anomalies_in_data(request.data_file)

        return AnomalyDetectionResponse(
            total_samples=results['total_samples'],
            anomalies_detected=results['anomalies_detected'],
            anomaly_percentage=results['anomaly_percentage'],
            model_type=results['model_type'],
            anomalous_orders=results.get('anomalous_orders'),
            predictions=results['predictions'],
            scores=results['scores']
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Anomaly detection failed: {str(e)}")

@app.post("/ai/detect-upload")
async def detect_anomalies_upload(file: UploadFile = File(...)):
    """
    Detect anomalies in uploaded CSV file using the trained AI Agent
    """
    try:
        if ai_agent.current_model is None:
            raise HTTPException(
                status_code=400,
                detail="No trained model available. Please train the model first using /ai/train"
            )

        # Read uploaded file
        content = await file.read()

        # Limit file size (10MB)
        if len(content) > 10 * 1024 * 1024:
            raise HTTPException(status_code=400, detail="File too large. Maximum size is 10MB")

        df = pd.read_csv(io.BytesIO(content))

        # Limit number of rows to prevent memory issues
        if len(df) > 10000:
            raise HTTPException(status_code=400, detail="Too many rows. Maximum 10,000 rows allowed")

        # Save temporarily for processing
        temp_path = f"/tmp/{file.filename}"
        with open(temp_path, 'wb') as f:
            f.write(content)

        try:
            # Detect anomalies
            results = ai_agent.detect_anomalies_in_data(temp_path)

            return {
                "filename": file.filename,
                "total_samples": results['total_samples'],
                "anomalies_detected": results['anomalies_detected'],
                "anomaly_percentage": round(results['anomaly_percentage'], 2),
                "model_type": results['model_type'],
                "anomalous_orders": results.get('anomalous_orders', []),
                "predictions": results['predictions'],
                "scores": [round(float(score), 4) for score in results['scores']]
            }

        finally:
            # Clean up temp file
            if os.path.exists(temp_path):
                os.remove(temp_path)

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Anomaly detection failed: {str(e)}")

@app.get("/ai/status")
async def get_ai_agent_status():
    """
    Get the current status of the AI Agent
    """
    return {
        "model_trained": ai_agent.current_model is not None,
        "model_type": ai_agent.model_type,
        "model_directory": ai_agent.model_dir,
        "available_models": ["isolation_forest", "xgboost", "rigmarole"],
        "training_files_required": [
            "statistical_features.csv",
            "supervised_features.csv",
            "unsupervised_features.csv"
        ]
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

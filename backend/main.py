import os
import io
import json
import requests
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from pydantic import BaseModel
from typing import List, Dict, Any

from llm_service import analyze_safety
from pdf_service import generate_pdf_report

app = FastAPI(title="MedGuard API", description="Clinical Intelligence System")

# LLM Service Configuration
LLM_URL = "http://localhost:11434/api/generate"

# CORS configuration
origins = [
    "http://localhost:5173",  # React default port
    "http://127.0.0.1:5173",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class AnalysisRequest(BaseModel):
    patient_data: Dict[str, Any]
    medication_data: List[Dict[str, Any]]

# --- Endpoints ---

from fastapi.responses import Response, StreamingResponse
import asyncio
import base64

@app.post("/analyze/stream")
async def analyze_data_stream(request: AnalysisRequest):
    async def event_generator():
        try:
            # Create the generator from llm_service
            gen = analyze_safety(request.patient_data, request.medication_data)
            
            final_report = None
            for item in gen:
                if isinstance(item, str):
                    # It's a log message
                    yield f"data: {json.dumps({'type': 'log', 'message': item})}\n\n"
                elif isinstance(item, dict):
                    # It's the final report
                    final_report = item
                
                # Small sleep to ensure smooth UI updates and prevent saturating the event loop
                await asyncio.sleep(0.1)
            
            if final_report:
                # 2. Call PDF Service
                pdf_bytes = generate_pdf_report(final_report)
                # Convert PDF to base64 to send via SSE
                pdf_base64 = base64.b64encode(pdf_bytes).decode('utf-8')
                
                yield f"data: {json.dumps({'type': 'result', 'data': final_report, 'pdf': pdf_base64})}\n\n"
            else:
                 yield f"data: {json.dumps({'type': 'error', 'message': 'Analysis failed to produce a report'})}\n\n"

        except Exception as e:
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")

@app.post("/analyze")
async def analyze_data(request: AnalysisRequest):
    try:
        # 1. Call LLM Service
        # Since analyze_safety is now a generator, consume it to get the last item
        gen = analyze_safety(request.patient_data, request.medication_data)
        analysis_result = None
        for item in gen:
            if isinstance(item, dict):
                analysis_result = item
        
        if not analysis_result:
            raise HTTPException(status_code=500, detail="Analysis failed")
        
        # 2. Call PDF Service
        pdf_bytes = generate_pdf_report(analysis_result)

        # Return PDF directly
        return Response(content=pdf_bytes, media_type="application/pdf", headers={"Content-Disposition": "attachment; filename=report.pdf"})

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/")
def read_root():
    return {"message": "MedGuard Backend is running", "status": "healthy"}

@app.get("/health")
async def health_check():
    """Comprehensive health check for all services"""
    health_status = {
        "backend": "healthy",
        "ollama": "unknown",
        "model": "unknown"
    }
    
    # Check Ollama connectivity
    try:
        response = requests.get("http://localhost:11434/api/tags", timeout=2)
        if response.status_code == 200:
            health_status["ollama"] = "healthy"
            models = response.json().get("models", [])
            # Check if required model exists
            if any("deepseek-r1:1.5b" in m.get("name", "") for m in models):
                health_status["model"] = "available"
            else:
                health_status["model"] = "missing"
        else:
            health_status["ollama"] = "unhealthy"
    except Exception as e:
        health_status["ollama"] = f"error: {str(e)}"
    
    # Determine overall status
    if health_status["ollama"] == "healthy" and health_status["model"] == "available":
        overall_status = "healthy"
        status_code = 200
    else:
        overall_status = "degraded"
        status_code = 503
    
    return {"status": overall_status, "services": health_status}

@app.on_event("startup")
async def startup_event():
    """Check services on startup"""
    print("\n🚀 MedGuard Backend Starting...")
    print("================================")
    
    # Check Ollama
    try:
        response = requests.get("http://localhost:11434/api/tags", timeout=3)
        if response.status_code == 200:
            print("✓ Ollama LLM service: Connected")
            models = response.json().get("models", [])
            model_names = [m.get("name", "") for m in models]
            print(f"  Available models: {', '.join(model_names[:3])}")
            
            # Auto-detect best model
            if model_names:
                try:
                    from utils.ollama_utils import select_best_model
                    selected_model = select_best_model(model_names)
                    print(f"  ✓ Using model: {selected_model}")
                except Exception as e:
                    print(f"  ✓ Using first available: {model_names[0]}")
            else:
                print("  ⚠ No Ollama models found")
                print("  Run: ollama pull <model-name> to install a model")
                print("  Recommended: ollama pull deepseek-r1:1.5b")
        else:
            print("✗ Ollama LLM service: Not responding")
    except Exception as e:
        print(f"✗ Ollama LLM service: Error - {e}")
        print("  Make sure Ollama is running: ollama serve")
    
    print("================================\n")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

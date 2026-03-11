"""
FireReach – FastAPI Server
Serves the API and static frontend.
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel, EmailStr
import os

from backend.agent import run_agent

app = FastAPI(title="FireReach – Autonomous Outreach Engine", version="1.0.0")

# CORS for local dev
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class OutreachRequest(BaseModel):
    icp: str
    company: str
    email: str


@app.post("/api/outreach")
async def generate_outreach(req: OutreachRequest):
    """Run the full agentic outreach workflow."""
    if not req.icp.strip() or not req.company.strip() or not req.email.strip():
        raise HTTPException(status_code=400, detail="All fields are required.")

    try:
        result = run_agent(
            company_name=req.company.strip(),
            user_icp=req.icp.strip(),
            recipient_email=req.email.strip(),
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Serve frontend
frontend_dir = os.path.join(os.path.dirname(__file__), "..", "frontend")
if os.path.isdir(frontend_dir):
    app.mount("/static", StaticFiles(directory=frontend_dir), name="static")

    @app.get("/")
    async def serve_index():
        return FileResponse(os.path.join(frontend_dir, "index.html"))

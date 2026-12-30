import json
import uuid
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from src.core.llm_client import LocalLLMClient
from src.core.orchestrator import AgentOrchestrator
from src.sandbox.docker_runner import DockerSandboxRunner
from pathlib import Path
from fastapi.responses import FileResponse


app = FastAPI(title="Local-First Multi-Agent Sandbox")
llm_client = LocalLLMClient()
docker_runner = DockerSandboxRunner()
orchestrator = AgentOrchestrator(llm=llm_client, runner=docker_runner)

class TaskRequest(BaseModel):
    task: str = Field(..., min_length=5, max_length=4000)
    require_hitl_for_writes: bool = True

class ApprovalRequest(BaseModel):
    approved: bool

@app.get("/")
async def serve_ui():
    return FileResponse(Path(__file__).parent / "static" / "index.html")
    
@app.post("/runs/stream")
async def start_agent_run(req: TaskRequest):
    run_id = uuid.uuid4().hex[:12]

    async def event_stream():
        async for event in orchestrator.run(run_id, req.task, req.require_hitl_for_writes):
            yield f"data: {json.dumps(event)}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")

@app.post("/runs/{run_id}/approve")
async def approve_step(run_id: str, req: ApprovalRequest):
    ok = orchestrator.resolve_approval(run_id, req.approved)
    if not ok:
        raise HTTPException(status_code=404, detail="No pending approval found for this run_id")
    return {"run_id": run_id, "approved": req.approved}
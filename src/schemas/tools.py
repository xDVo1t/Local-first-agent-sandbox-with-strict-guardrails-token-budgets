from typing import Literal, Union
from pydantic import BaseModel, Field, field_validator

class RunPythonTool(BaseModel):
    thought: str = Field(..., max_length=500, description="Brief reasoning for this step")
    action: Literal["run_python"]
    code: str = Field(..., max_length=4000, description="Self-contained Python code to run")
    timeout_sec: int = Field(default=10, ge=1, le=30)

class WriteFileTool(BaseModel):
    thought: str = Field(..., max_length=500, description="Brief reasoning for writing this file")
    action: Literal["write_file"]
    path: str = Field(..., pattern=r"^[a-zA-Z0-9_\-./]+$")
    content: str = Field(..., max_length=10000)

    @field_validator("path")
    @classmethod
    def check_relative_path(cls, v: str) -> str:
        if ".." in v or v.startswith("/") or v.startswith("\\"):
            raise ValueError("Path traversal forbidden: must be relative to /workspace")
        return v

class FinalAnswerTool(BaseModel):
    thought: str = Field(..., max_length=500)
    action: Literal["final_answer"]
    answer: str = Field(..., max_length=4000)
    generated_files: list[str] = Field(default_factory=list)

class AgentDecision(BaseModel):
    """Wrapper object required because llama.cpp GBNF works cleanest on a root object."""
    step: Union[RunPythonTool, WriteFileTool, FinalAnswerTool] = Field(..., discriminator="action")
import os
import time
import uuid
from pathlib import Path
import docker
from docker.errors import ContainerError, DockerException

class DockerSandboxRunner:
    def __init__(self, image: str = "agent-sandbox:latest", base_workspace: str = "./workspaces"):
        self.client = docker.from_env()
        self.image = image
        self.base_workspace = Path(base_workspace).resolve()
        self.base_workspace.mkdir(parents=True, exist_ok=True)

    def create_session_dir(self, session_id: str) -> Path:
        session_dir = (self.base_workspace / session_id).resolve()
        if not str(session_dir).startswith(str(self.base_workspace)):
            raise ValueError("Invalid session directory path")
        session_dir.mkdir(parents=True, exist_ok=True)
        return session_dir

    def execute_python(self, session_id: str, code: str, timeout_sec: int = 10) -> dict:
        session_dir = self.create_session_dir(session_id)
        script_name = f"_run_{uuid.uuid4().hex[:8]}.py"
        script_path = session_dir / script_name
        script_path.write_text(code, encoding="utf-8")

        container = None
        start_time = time.perf_counter()
        try:
            container = self.client.containers.run(
                image=self.image,
                command=["python", "-I", f"/workspace/{script_name}"],
                working_dir="/workspace",
                volumes={
                    str(session_dir): {"bind": "/workspace", "mode": "rw"}
                },
                network_disabled=True,       # Zero internet or LAN access
                read_only=True,              # Immutable root filesystem
                tmpfs={"/tmp": "size=64m,noexec"},  # Writable /tmp for matplotlib cache
                mem_limit="512m",            # Hard RAM ceiling
                memswap_limit="512m",        # Disable swap abuse
                nano_cpus=1_000_000_000,     # Cap at 1.0 CPU core
                pids_limit=64,               # Prevent fork bombs
                cap_drop=["ALL"],            # Drop all Linux capabilities
                security_opt=["no-new-privileges:true"],
                detach=True,
            )

            result = container.wait(timeout=timeout_sec)
            logs = container.logs(stdout=True, stderr=True).decode("utf-8", errors="replace")
            elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)

            return {
                "exit_code": result.get("StatusCode", -1),
                "output": logs[:4000],  # Cap stdout to protect LLM context window
                "duration_ms": elapsed_ms,
                "timed_out": False,
            }

        except Exception as e:
            elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)
            is_timeout = "Read timed out" in str(e) or "timed out" in str(e).lower()
            return {
                "exit_code": -1,
                "output": f"Execution halted: {'Timeout exceeded' if is_timeout else str(e)}",
                "duration_ms": elapsed_ms,
                "timed_out": is_timeout,
            }
        finally:
            if container is not None:
                try:
                    container.remove(force=True)
                except DockerException:
                    pass
            if script_path.exists():
                script_path.unlink(missing_ok=True)
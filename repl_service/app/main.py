import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Header, HTTPException

from app.kernel_manager import kernel_pool
from app.schemas import ExecuteRequest, ExecuteResult, KernelRequest, KernelResponse, OutputItem

REPL_SECRET = os.environ.get("REPL_SECRET", "changeme")


def verify_secret(x_repl_secret: str = Header(default="")):
    if x_repl_secret != REPL_SECRET:
        raise HTTPException(status_code=403, detail="Forbidden")


@asynccontextmanager
async def lifespan(app: FastAPI):
    await kernel_pool.start()
    yield
    await kernel_pool.stop()


app = FastAPI(title="REPL Service", lifespan=lifespan)


@app.post("/kernels", response_model=KernelResponse)
async def get_or_create_kernel(
    body: KernelRequest,
    x_repl_secret: str = Header(default=""),
):
    verify_secret(x_repl_secret)
    kernel_id, entry = await kernel_pool.get_or_create(body.chat_id)
    return KernelResponse(kernel_id=kernel_id, status="idle")


@app.post("/execute", response_model=ExecuteResult)
async def execute_code(
    body: ExecuteRequest,
    x_repl_secret: str = Header(default=""),
):
    verify_secret(x_repl_secret)
    entry = await kernel_pool.get_by_kernel_id(body.kernel_id)
    if not entry:
        raise HTTPException(status_code=404, detail="Kernel not found")

    # Prepend workspace setup code
    workspace = f"/app/workspace/{entry.chat_id}"
    os.makedirs(workspace, exist_ok=True)
    os.makedirs("/app/workspace/uploads", exist_ok=True)

    preamble = f"""
import os
WORKSPACE = "{workspace}"
UPLOADS = "/app/workspace/uploads"
os.makedirs(WORKSPACE, exist_ok=True)
"""
    full_code = preamble + "\n" + body.code

    result = await kernel_pool.execute(entry, full_code, timeout=body.timeout)

    return ExecuteResult(
        status=result["status"],
        stdout=result["stdout"],
        stderr=result["stderr"],
        outputs=[OutputItem(type=o["type"], data=o["data"]) for o in result["outputs"]],
        execution_count=result["execution_count"],
        duration_ms=result["duration_ms"],
    )


@app.post("/kernels/{kernel_id}/restart")
async def restart_kernel(
    kernel_id: str,
    x_repl_secret: str = Header(default=""),
):
    verify_secret(x_repl_secret)
    await kernel_pool.restart(kernel_id)
    return {"status": "idle"}


@app.delete("/kernels/{kernel_id}")
async def delete_kernel(
    kernel_id: str,
    x_repl_secret: str = Header(default=""),
):
    verify_secret(x_repl_secret)
    await kernel_pool.shutdown(kernel_id)
    return {"status": "terminated"}


@app.get("/health")
async def health():
    return {"status": "ok", "kernels": len(kernel_pool._kernels)}

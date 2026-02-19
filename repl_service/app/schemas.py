from pydantic import BaseModel


class KernelRequest(BaseModel):
    chat_id: str


class KernelResponse(BaseModel):
    kernel_id: str
    status: str


class ExecuteRequest(BaseModel):
    kernel_id: str
    code: str
    timeout: int = 120


class OutputItem(BaseModel):
    type: str  # "text/plain", "application/vnd.plotly.v1+json", "image/png", etc.
    data: object


class ExecuteResult(BaseModel):
    status: str  # "ok" | "error"
    stdout: str
    stderr: str
    outputs: list[OutputItem]
    execution_count: int
    duration_ms: int

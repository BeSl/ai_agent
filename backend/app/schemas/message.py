import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel


class MessageCreate(BaseModel):
    content: str
    attached_file_ids: list[uuid.UUID] = []


class ContentBlock(BaseModel):
    type: str  # "text" | "chart" | "table" | "file" | "tool_call" | "error"
    # Remaining fields depend on type — stored as free JSON
    model_config = {"extra": "allow"}


class MessageResponse(BaseModel):
    id: uuid.UUID
    chat_id: uuid.UUID
    role: str
    text_content: str | None
    content_blocks: list[dict[str, Any]]
    attached_file_ids: list[Any]
    created_at: datetime

    model_config = {"from_attributes": True}

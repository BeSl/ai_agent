import uuid
from datetime import datetime

from pydantic import BaseModel


class FileResponse(BaseModel):
    id: uuid.UUID
    original_name: str
    mime_type: str | None
    size_bytes: int
    chat_id: uuid.UUID | None
    created_at: datetime

    model_config = {"from_attributes": True}

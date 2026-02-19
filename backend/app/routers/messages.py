import json
import uuid

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.message import MessageCreate, MessageResponse
from app.services.agent_service import agent_service
from app.services.chat_service import chat_service

router = APIRouter(prefix="/api/chats", tags=["messages"])


@router.get("/{chat_id}/messages", response_model=list[MessageResponse])
async def get_messages(
    chat_id: uuid.UUID,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
):
    chat = await chat_service.get_chat(db, chat_id)
    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found")
    return await chat_service.get_messages(db, chat_id, limit=limit)


@router.post("/{chat_id}/messages/stream")
async def stream_message(
    chat_id: uuid.UUID,
    body: MessageCreate,
    db: AsyncSession = Depends(get_db),
):
    chat = await chat_service.get_chat(db, chat_id)
    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found")

    async def event_generator():
        async for chunk in agent_service.stream_response(
            chat_id=chat_id,
            user_message=body.content,
            attached_file_ids=body.attached_file_ids,
            db=db,
        ):
            yield chunk

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        },
    )

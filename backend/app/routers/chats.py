import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.chat import ChatCreate, ChatResponse, ChatUpdate
from app.services.chat_service import chat_service

router = APIRouter(prefix="/api/chats", tags=["chats"])


@router.get("", response_model=list[ChatResponse])
async def list_chats(db: AsyncSession = Depends(get_db)):
    return await chat_service.list_chats(db)


@router.post("", response_model=ChatResponse, status_code=201)
async def create_chat(body: ChatCreate, db: AsyncSession = Depends(get_db)):
    return await chat_service.create_chat(db, title=body.title)


@router.get("/{chat_id}", response_model=ChatResponse)
async def get_chat(chat_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    chat = await chat_service.get_chat(db, chat_id)
    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found")
    return chat


@router.patch("/{chat_id}", response_model=ChatResponse)
async def update_chat(
    chat_id: uuid.UUID, body: ChatUpdate, db: AsyncSession = Depends(get_db)
):
    chat = await chat_service.update_chat(db, chat_id, body.title)
    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found")
    return chat


@router.delete("/{chat_id}", status_code=204)
async def delete_chat(chat_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    deleted = await chat_service.delete_chat(db, chat_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Chat not found")
    # Also clean up REPL kernel
    from app.services.repl_service import repl_service
    await repl_service.delete_kernel(str(chat_id))

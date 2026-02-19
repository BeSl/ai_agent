import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.chat import Chat, Message


class ChatService:
    async def list_chats(self, db: AsyncSession) -> list[Chat]:
        result = await db.execute(select(Chat).order_by(Chat.updated_at.desc()))
        return list(result.scalars().all())

    async def create_chat(self, db: AsyncSession, title: str = "New Chat") -> Chat:
        chat = Chat(title=title)
        db.add(chat)
        await db.commit()
        await db.refresh(chat)
        return chat

    async def get_chat(self, db: AsyncSession, chat_id: uuid.UUID) -> Chat | None:
        result = await db.execute(select(Chat).where(Chat.id == chat_id))
        return result.scalar_one_or_none()

    async def update_chat(
        self, db: AsyncSession, chat_id: uuid.UUID, title: str
    ) -> Chat | None:
        chat = await self.get_chat(db, chat_id)
        if not chat:
            return None
        chat.title = title
        await db.commit()
        await db.refresh(chat)
        return chat

    async def delete_chat(self, db: AsyncSession, chat_id: uuid.UUID) -> bool:
        chat = await self.get_chat(db, chat_id)
        if not chat:
            return False
        await db.delete(chat)
        await db.commit()
        return True

    async def get_messages(
        self, db: AsyncSession, chat_id: uuid.UUID, limit: int = 100
    ) -> list[Message]:
        result = await db.execute(
            select(Message)
            .where(Message.chat_id == chat_id)
            .order_by(Message.created_at.asc())
            .limit(limit)
        )
        return list(result.scalars().all())

    async def save_message(
        self,
        db: AsyncSession,
        chat_id: uuid.UUID,
        role: str,
        text_content: str | None,
        content_blocks: list,
        attached_file_ids: list | None = None,
    ) -> Message:
        msg = Message(
            chat_id=chat_id,
            role=role,
            text_content=text_content,
            content_blocks=content_blocks,
            attached_file_ids=[str(fid) for fid in (attached_file_ids or [])],
        )
        db.add(msg)
        # Touch the parent chat updated_at
        await db.execute(
            select(Chat).where(Chat.id == chat_id)
        )
        await db.commit()
        await db.refresh(msg)
        return msg


chat_service = ChatService()

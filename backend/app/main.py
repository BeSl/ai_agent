from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import Base, engine
from app.routers import chats, files, messages, settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create DB tables on startup (Alembic handles migrations in production)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    # Cleanup
    from app.services.repl_service import repl_service
    await repl_service.close()
    await engine.dispose()


app = FastAPI(
    title="AI Analytics Agent",
    description="Chat-based data analytics platform with LLM, ClickHouse, and Python REPL",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chats.router)
app.include_router(messages.router)
app.include_router(files.router)
app.include_router(settings.router)


@app.get("/api/health")
async def health():
    return {"status": "ok"}

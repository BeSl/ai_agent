import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.file import FileResponse as FileResponseSchema
from app.services.file_service import file_service

router = APIRouter(prefix="/api/files", tags=["files"])

MAX_FILE_SIZE = 100 * 1024 * 1024  # 100 MB


@router.post("/upload", response_model=FileResponseSchema, status_code=201)
async def upload_file(
    file: UploadFile,
    chat_id: uuid.UUID | None = None,
    db: AsyncSession = Depends(get_db),
):
    data = await file.read()
    if len(data) > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="File too large (max 100 MB)")

    record = await file_service.save_upload(
        db=db,
        file_data=data,
        original_name=file.filename or "upload",
        chat_id=chat_id,
    )
    return record


@router.get("", response_model=list[FileResponseSchema])
async def list_files(
    chat_id: uuid.UUID | None = None,
    db: AsyncSession = Depends(get_db),
):
    return await file_service.list_files(db, chat_id=chat_id)


@router.get("/{file_id}/download")
async def download_file(file_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    record = await file_service.get_file(db, file_id)
    if not record:
        raise HTTPException(status_code=404, detail="File not found")
    path = file_service.get_file_path(record)
    if not path.exists():
        raise HTTPException(status_code=404, detail="File not found on disk")
    return FileResponse(
        path=str(path),
        filename=record.original_name,
        media_type=record.mime_type or "application/octet-stream",
    )

import asyncio
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.models.participant import Participant
from app.models.selfie import Selfie
from app.models.task import Task
from app.services.image_processing import render_name_sign_card
from app.storage import get_storage_backend
from app.storage.local import LocalStorageBackend

router = APIRouter()


async def _fallback_card_args(db: AsyncSession, storage_path: str) -> tuple[str, str | None] | None:
    result = await db.execute(
        select(Selfie, Participant, Task)
        .join(Participant, Selfie.participant_id == Participant.id)
        .outerjoin(Task, Selfie.task_id == Task.id)
        .where(
            or_(
                Selfie.storage_key == storage_path,
                Selfie.thumbnail_storage_key == storage_path,
            )
        )
        .limit(1)
    )
    row = result.first()
    if not row:
        return None
    selfie, participant, task = row
    meta = selfie.metadata_json or {}
    name = str(meta.get("partner_name") or participant.display_name or "Guest").strip()
    return name, (task.title if task else None)


def _write_fallback(path: Path, name: str, subtitle: str | None) -> None:
    data = render_name_sign_card(name, subtitle)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def _file_response(path: Path, storage_path: str) -> FileResponse:
    media_type = "image/png" if storage_path.endswith(".png") else "image/jpeg"
    return FileResponse(
        path, media_type=media_type, headers={"Cache-Control": "public, max-age=86400"}
    )


@router.get("/media/{storage_path:path}")
async def serve_local_media(storage_path: str, db: AsyncSession = Depends(get_db)):
    """Serve files from local storage backend (development)."""
    storage = get_storage_backend()
    if not isinstance(storage, LocalStorageBackend):
        raise HTTPException(status_code=404, detail="Not found")
    try:
        path = storage.resolve_path(storage_path)
    except Exception:
        raise HTTPException(status_code=404, detail="Not found") from None
    if path.is_file():
        return _file_response(path, storage_path)

    args = await _fallback_card_args(db, storage_path)
    if not args:
        raise HTTPException(status_code=404, detail="Not found")
    # Render once off the event loop and keep it on disk; later requests are plain file reads.
    await asyncio.to_thread(_write_fallback, path, *args)
    return _file_response(path, storage_path)

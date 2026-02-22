import os
import secrets
from pathlib import Path

from fastapi import HTTPException, UploadFile, status

from app.core.config import get_settings

ALLOWED_EXTENSIONS = {".txt", ".md", ".csv", ".pdf", ".docx", ".png", ".jpg", ".jpeg"}


def save_upload_file(upload: UploadFile) -> str:
    settings = get_settings()

    suffix = Path(upload.filename or "").suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Desteklenmeyen dosya uzantisi: {suffix}",
        )

    os.makedirs(settings.upload_dir, exist_ok=True)

    safe_name = f"{secrets.token_hex(8)}{suffix}"
    target_path = Path(settings.upload_dir) / safe_name

    content = upload.file.read()
    size_limit = settings.max_upload_size_mb * 1024 * 1024
    if len(content) > size_limit:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Dosya boyutu {settings.max_upload_size_mb}MB limitini asiyor",
        )

    with open(target_path, "wb") as f:
        f.write(content)

    upload.file.seek(0)
    return str(target_path)

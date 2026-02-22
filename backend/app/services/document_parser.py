from pathlib import Path

from fastapi import HTTPException, status
from langchain_community.document_loaders import Docx2txtLoader, PyPDFLoader


def extract_text(file_path: str) -> str:
    path = Path(file_path)
    suffix = path.suffix.lower()

    if suffix in {".txt", ".md", ".csv"}:
        return path.read_text(encoding="utf-8", errors="ignore")

    if suffix == ".pdf":
        pages = PyPDFLoader(file_path).load()
        return "\n\n".join(p.page_content for p in pages)

    if suffix == ".docx":
        docs = Docx2txtLoader(file_path).load()
        return "\n\n".join(d.page_content for d in docs)

    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="Dosya tipi desteklenmiyor",
    )

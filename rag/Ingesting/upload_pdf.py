from uuid import uuid4
import shutil
from pathlib import Path

from fastapi import Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from auth.db import get_db
from auth.security import get_current_user
from rag.models import Document
from auth.models import User
from rag.config import UPLOAD_DIR, MAX_FILES, MAX_FILE_SIZE_BYTES



async def upload_pdfs(
    files: list[UploadFile] = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    if len(files) > MAX_FILES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"You can upload a maximum of {MAX_FILES} PDF files at a time."
        )
    
    uploaded_documents = []

    try:
        for file in files:
            if not file.filename or not file.filename.lower().endswith(".pdf"):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"{file.filename} is not a PDF.",
                )

            if file.size is not None and file.size > MAX_FILE_SIZE_BYTES:
                raise HTTPException(
                    status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                    detail=f"{file.filename} exceeds the 10 MB limit.",
                )

            unique_filename = f"{uuid4()}.pdf"
            file_path = UPLOAD_DIR / unique_filename

            with file_path.open("wb") as buffer:
                shutil.copyfileobj(file.file, buffer)

            file_size = file_path.stat().st_size
            if file_size > MAX_FILE_SIZE_BYTES:
                file_path.unlink(missing_ok=True)
                raise HTTPException(
                    status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                    detail=f"{file.filename} exceeds the 10 MB limit.",
                )

            with file_path.open("rb") as uploaded:
                if uploaded.read(5) != b"%PDF-":
                    file_path.unlink(missing_ok=True)
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"{file.filename} is not a valid PDF.",
                    )

            document = Document(
                user_id=current_user.id,
                filename=file.filename,
                file_path=str(file_path),
            )

            db.add(document)
            db.flush()

            uploaded_documents.append(
                {
                    "document_id": document.id,
                    "filename": document.filename,
                    "file_path": document.file_path,
                }
            )
    except Exception:
        db.rollback()
        for document in uploaded_documents:
            Path(document["file_path"]).unlink(missing_ok=True)
        raise

    return {
        "message": "Files uploaded successfully.",
        "documents": uploaded_documents,
    }
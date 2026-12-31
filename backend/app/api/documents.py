import asyncio
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.config import ROOT_DIR
from app.core.database import get_db
from app.models.document import Document, DocumentChunk
from app.models.user import User
from app.schemas.document import (
    DocumentChunkPreview,
    DocumentDetailResponse,
    DocumentResponse,
)
from app.services.chunking import split_pages_into_chunks
from app.services.document_parser import extract_text_from_file
from app.services.embeddings import embed_documents

router = APIRouter(prefix="/documents", tags=["Documents"])

ALLOWED_EXTENSIONS = {"pdf", "docx", "txt"}
MAX_FILE_SIZE_BYTES = 15 * 1024 * 1024  # 15 MB
UPLOADS_DIR = ROOT_DIR / "uploads"


@router.post(
    "/upload",
    response_model=DocumentResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_document(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    safe_filename = Path(file.filename or "documento").name
    ext = Path(safe_filename).suffix.lower().lstrip(".")

    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Formato '.{ext}' não suportado. Envie PDF, DOCX ou TXT.",
        )

    content_bytes = await file.read()
    file_size = len(content_bytes)

    if file_size == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="O arquivo enviado está vazio.",
        )

    if file_size > MAX_FILE_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="O arquivo excede o limite máximo de 15 MB.",
        )

    user_dir = UPLOADS_DIR / str(current_user.id)
    user_dir.mkdir(parents=True, exist_ok=True)
    stored_path = user_dir / f"{uuid.uuid4()}.{ext}"
    stored_path.write_bytes(content_bytes)

    document = Document(
        user_id=current_user.id,
        filename=safe_filename,
        file_type=ext,
        file_size_bytes=file_size,
        storage_path=str(stored_path),
        status="processing",
    )
    db.add(document)
    await db.commit()
    await db.refresh(document)

    try:
        pages, page_count = await asyncio.to_thread(
            extract_text_from_file, stored_path, ext
        )
        chunks = split_pages_into_chunks(pages)

        if not chunks:
            raise ValueError(
                "Não foi possível extrair texto do arquivo (verifique se o PDF não é apenas imagem escaneada)."
            )

        texts = [chunk.content for chunk in chunks]
        vectors = await asyncio.to_thread(embed_documents, texts)

        chunk_models = [
            DocumentChunk(
                document_id=document.id,
                user_id=current_user.id,
                chunk_index=chunk.chunk_index,
                page_number=chunk.page_number,
                content=chunk.content,
                embedding=vector,
            )
            for chunk, vector in zip(chunks, vectors)
        ]

        db.add_all(chunk_models)
        document.status = "ready"
        document.chunk_count = len(chunk_models)
        document.page_count = page_count
        await db.commit()
        await db.refresh(document)
        return document

    except Exception as exc:
        await db.rollback()
        document.status = "failed"
        document.error_message = str(exc)
        db.add(document)
        await db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Erro ao processar documento: {exc}",
        )


@router.get("", response_model=list[DocumentResponse])
async def list_documents(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Document)
        .where(Document.user_id == current_user.id)
        .order_by(Document.created_at.desc())
    )
    return result.scalars().all()


@router.get("/{document_id}", response_model=DocumentDetailResponse)
async def get_document(
    document_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Document).where(
            Document.id == document_id,
            Document.user_id == current_user.id,
        )
    )
    document = result.scalar_one_or_none()
    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Documento não encontrado.",
        )

    chunks_result = await db.execute(
        select(DocumentChunk)
        .where(
            DocumentChunk.document_id == document.id,
            DocumentChunk.user_id == current_user.id,
        )
        .order_by(DocumentChunk.chunk_index.asc())
        .limit(20)
    )
    chunks = chunks_result.scalars().all()

    return DocumentDetailResponse(
        id=document.id,
        filename=document.filename,
        file_type=document.file_type,
        file_size_bytes=document.file_size_bytes,
        status=document.status,
        chunk_count=document.chunk_count,
        page_count=document.page_count,
        error_message=document.error_message,
        created_at=document.created_at,
        chunks=[DocumentChunkPreview.model_validate(c) for c in chunks],
    )


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(
    document_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Document).where(
            Document.id == document_id,
            Document.user_id == current_user.id,
        )
    )
    document = result.scalar_one_or_none()
    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Documento não encontrado.",
        )

    stored_path = Path(document.storage_path)
    await db.delete(document)
    await db.commit()

    if stored_path.exists():
        stored_path.unlink(missing_ok=True)
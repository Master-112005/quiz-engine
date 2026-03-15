from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app import models, schemas
from app.config import settings
from app.database import get_db
from app.services.chunk_service import ChunkService
from app.services.pdf_service import PDFService

router = APIRouter(tags=["Ingestion"])


@router.post("/ingest", response_model=schemas.IngestResponse)
async def ingest_pdf(
    file: UploadFile = File(...),
    grade: str = Form(default="unknown"),
    subject: str = Form(default="general"),
    db: Session = Depends(get_db),
) -> schemas.IngestResponse:
    if not file.filename:
        raise HTTPException(status_code=400, detail="Missing file name.")
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    stored_file = await PDFService.save_upload_file(file, settings.pdf_storage_dir)
    extracted_text = PDFService.extract_text(stored_file)
    if not extracted_text:
        raise HTTPException(status_code=400, detail="No readable text found in the PDF.")

    source = models.Source(filename=file.filename, grade=grade, subject=subject)
    db.add(source)
    db.commit()
    db.refresh(source)

    structured_chunks = ChunkService.create_structured_chunks(source.id, extracted_text)
    if not structured_chunks:
        raise HTTPException(status_code=400, detail="Unable to create chunks from extracted text.")

    db_rows = [
        models.Chunk(source_id=source.id, chunk_text=item["text"], topic=item["topic"])
        for item in structured_chunks
    ]
    db.add_all(db_rows)
    db.commit()

    for row in db_rows:
        db.refresh(row)

    return schemas.IngestResponse(
        source_id=source.id,
        filename=source.filename,
        chunks_created=len(db_rows),
        chunk_ids=[f"SRC_{row.source_id:03d}_CH_{row.id:03d}" for row in db_rows],
    )

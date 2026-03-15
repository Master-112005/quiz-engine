from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import get_db
from app.services.quiz_service import QuizService

router = APIRouter(tags=["Quiz"])


@router.post("/generate-quiz", response_model=schemas.GenerateQuizResponse)
def generate_quiz(
    payload: schemas.GenerateQuizRequest,
    db: Session = Depends(get_db),
) -> schemas.GenerateQuizResponse:
    query = db.query(models.Chunk)
    if payload.source_id is not None:
        query = query.filter(models.Chunk.source_id == payload.source_id)
    if payload.topic:
        query = query.filter(models.Chunk.topic.ilike(f"%{payload.topic}%"))

    chunks = query.order_by(models.Chunk.id.asc()).limit(payload.max_chunks).all()
    if not chunks:
        raise HTTPException(status_code=404, detail="No chunks found for quiz generation.")

    quiz_service = QuizService()
    generated_questions = []

    for chunk in chunks:
        questions = quiz_service.generate_and_store_for_chunk(db, chunk)
        for question in questions:
            generated_questions.append(
                schemas.GeneratedQuestion(
                    question_id=f"Q{question.id}",
                    chunk_id=chunk.id,
                    source_chunk_id=f"SRC_{chunk.source_id:03d}_CH_{chunk.id:03d}",
                    question=question.question,
                    type=question.type,
                    options=question.options or [],
                    difficulty=question.difficulty,
                )
            )

    return schemas.GenerateQuizResponse(
        generated_count=len(generated_questions),
        questions=generated_questions,
    )


@router.get("/quiz", response_model=schemas.QuizResponse)
def get_quiz(
    topic: Optional[str] = Query(default=None),
    difficulty: Optional[str] = Query(default=None),
    limit: int = Query(default=10, ge=1, le=50),
    db: Session = Depends(get_db),
) -> schemas.QuizResponse:
    query = db.query(models.Question, models.Chunk).join(
        models.Chunk, models.Question.chunk_id == models.Chunk.id
    )
    if topic:
        query = query.filter(models.Chunk.topic.ilike(f"%{topic}%"))
    if difficulty:
        query = query.filter(models.Question.difficulty == difficulty.lower())

    rows = query.order_by(models.Question.id.asc()).limit(limit).all()

    items = []
    for question, chunk in rows:
        items.append(
            schemas.QuestionRead(
                question_id=f"Q{question.id}",
                question=question.question,
                type=question.type,
                options=question.options or [],
                difficulty=question.difficulty,
                topic=chunk.topic,
                source_chunk_id=f"SRC_{chunk.source_id:03d}_CH_{chunk.id:03d}",
            )
        )

    return schemas.QuizResponse(items=items)

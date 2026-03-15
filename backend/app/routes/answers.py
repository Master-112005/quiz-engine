from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import get_db
from app.services.adaptive_service import AdaptiveService

router = APIRouter(tags=["Answers"])


def parse_question_id(question_id: str) -> int:
    cleaned = question_id.strip().upper()
    if cleaned.startswith("Q"):
        cleaned = cleaned[1:]
    if not cleaned.isdigit():
        raise HTTPException(status_code=400, detail="question_id must be numeric or prefixed with Q.")
    return int(cleaned)


@router.post("/submit-answer", response_model=schemas.SubmitAnswerResponse)
def submit_answer(
    payload: schemas.SubmitAnswerRequest,
    db: Session = Depends(get_db),
) -> schemas.SubmitAnswerResponse:
    question_pk = parse_question_id(payload.question_id)
    question = db.query(models.Question).filter(models.Question.id == question_pk).first()
    if question is None:
        raise HTTPException(status_code=404, detail="Question not found.")

    selected = payload.selected_answer.strip()
    correct_value = (question.correct_answer or "").strip()
    is_correct = selected.lower() == correct_value.lower()

    answer_row = models.StudentAnswer(
        student_id=payload.student_id.strip(),
        question_id=question.id,
        selected_answer=selected,
        is_correct=is_correct,
    )
    db.add(answer_row)
    db.commit()

    next_difficulty = AdaptiveService.next_difficulty(question.difficulty, is_correct)
    return schemas.SubmitAnswerResponse(correct=is_correct, next_difficulty=next_difficulty)

from typing import List, Optional

from pydantic import BaseModel, Field


class IngestResponse(BaseModel):
    source_id: int
    filename: str
    chunks_created: int
    chunk_ids: List[str]


class GenerateQuizRequest(BaseModel):
    source_id: Optional[int] = None
    topic: Optional[str] = None
    max_chunks: int = Field(default=5, ge=1, le=50)


class GeneratedQuestion(BaseModel):
    question_id: str
    chunk_id: int
    source_chunk_id: str
    question: str
    type: str
    options: List[str] = Field(default_factory=list)
    difficulty: str


class GenerateQuizResponse(BaseModel):
    generated_count: int
    questions: List[GeneratedQuestion]


class QuestionRead(BaseModel):
    question_id: str
    question: str
    type: str
    options: List[str] = Field(default_factory=list)
    difficulty: str
    topic: Optional[str] = None
    source_chunk_id: str


class QuizResponse(BaseModel):
    items: List[QuestionRead]


class SubmitAnswerRequest(BaseModel):
    student_id: str
    question_id: str
    selected_answer: str


class SubmitAnswerResponse(BaseModel):
    correct: bool
    next_difficulty: str

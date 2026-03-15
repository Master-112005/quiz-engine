# Peblo Quiz Engine

Peblo Quiz Engine is a modular backend-first quiz generation system that ingests educational PDFs, extracts and chunks content, generates quizzes with an LLM, stores structured data in SQLite, and serves adaptive quizzes through FastAPI APIs.

## Project Overview

This project implements the full pipeline:

`PDF -> Text Extraction -> Text Cleaning -> Text Chunking -> Database Storage -> LLM Quiz Generation -> Quiz APIs -> Student Answers -> Adaptive Difficulty`

Backend quality is prioritized with clean architecture and separated responsibilities across app layers.

## System Architecture

- **Ingestion Layer**: Upload PDF and extract text (`pdf_service.py` + `/ingest`)
- **Chunking Layer**: Split educational text into 200-400 word chunks (`chunk_service.py`)
- **Storage Layer**: Persist sources, chunks, questions, and student answers (SQLAlchemy + SQLite)
- **Generation Layer**: Use an LLM to generate structured quiz questions (`quiz_service.py` + prompt in `utils/prompts.py`)
- **Serving Layer**: Provide filtered quiz retrieval and answer submission APIs (`/quiz`, `/submit-answer`)
- **Adaptive Layer**: Adjust next question difficulty using correctness (`adaptive_service.py`)

## Folder Structure

```text
peblo-quiz-engine/
  backend/
    app/
      main.py
      config.py
      database.py
      models.py
      schemas.py
      services/
        pdf_service.py
        chunk_service.py
        quiz_service.py
        adaptive_service.py
      routes/
        ingest.py
        quiz.py
        answers.py
      utils/
        prompts.py
    data/
      pdfs/
    requirements.txt
    .env.example
  frontend/
    index.html
    quiz.html
    app.js
    style.css
  sample_outputs/
    chunks.json
    questions.json
    api_example.json
  docker-compose.yml
  Dockerfile
  README.md
  .gitignore
```

## Installation Instructions

1. Clone or open this project folder.
2. Create and activate a Python virtual environment.
3. Install dependencies:

```bash
cd backend
pip install -r requirements.txt
```

## Environment Setup

1. Copy `.env.example` to `.env` inside the `backend` folder.
2. Set values:

```env
LLM_API_KEY=your_api_key_here
DATABASE_URL=sqlite:///quiz.db
```

Notes:
- Do not commit `.env`.
- If `LLM_API_KEY` is missing, fallback quiz generation will still produce valid placeholder questions.

## Running Backend

From the `backend` directory:

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

- API docs: `http://localhost:8000/docs`
- Health check: `http://localhost:8000/health`
- Demo UI: `http://localhost:8000/frontend/index.html`

## API Documentation

### 1) POST `/ingest`

Uploads a PDF, extracts text, chunks content, and stores chunks.

- **Form Data**:
  - `file` (PDF, required)
  - `grade` (optional)
  - `subject` (optional)

### 2) POST `/generate-quiz`

Generates quiz questions from stored chunks using the LLM.

- **JSON Body**:
```json
{
  "source_id": 1,
  "topic": null,
  "max_chunks": 5
}
```

### 3) GET `/quiz?topic=&difficulty=`

Returns quiz questions filtered by topic and difficulty.

- **Example**: `/quiz?topic=triangle&difficulty=easy`

### 4) POST `/submit-answer`

Stores answer correctness and returns adaptive next difficulty.

- **JSON Body**:
```json
{
  "student_id": "S001",
  "question_id": "Q12",
  "selected_answer": "3"
}
```

- **Response**:
```json
{
  "correct": true,
  "next_difficulty": "medium"
}
```

## Testing Instructions

### Quick Manual Flow

1. Start backend with Uvicorn.
2. Call `/ingest` with a sample educational PDF.
3. Call `/generate-quiz`.
4. Call `/quiz` with `difficulty` filter.
5. Call `/submit-answer` and verify adaptive difficulty changes.

### Example cURL Commands

```bash
curl -X POST "http://localhost:8000/ingest" \
  -F "file=@sample.pdf" \
  -F "grade=7" \
  -F "subject=Math"
```

```bash
curl -X POST "http://localhost:8000/generate-quiz" \
  -H "Content-Type: application/json" \
  -d "{\"source_id\":1,\"max_chunks\":3}"
```

```bash
curl "http://localhost:8000/quiz?difficulty=easy"
```

```bash
curl -X POST "http://localhost:8000/submit-answer" \
  -H "Content-Type: application/json" \
  -d "{\"student_id\":\"S001\",\"question_id\":\"Q1\",\"selected_answer\":\"3\"}"
```

## Deployment Instructions

### Docker

From project root:

```bash
docker compose up --build
```

Backend runs at `http://localhost:8000`.

## Sample Outputs Explanation

- `sample_outputs/chunks.json`: Example output after text extraction and chunking.
- `sample_outputs/questions.json`: Example LLM-generated questions with source chunk traceability.
- `sample_outputs/api_example.json`: Example response format for `/quiz`.

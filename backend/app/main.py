from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.database import Base, engine
from app.routes import answers, ingest, quiz

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Peblo Quiz Engine",
    description="PDF to adaptive-quiz pipeline powered by an LLM.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(ingest.router)
app.include_router(quiz.router)
app.include_router(answers.router)

frontend_dir = Path(__file__).resolve().parents[2] / "frontend"
if frontend_dir.exists():
    app.mount("/frontend", StaticFiles(directory=str(frontend_dir)), name="frontend")

    @app.get("/", include_in_schema=False)
    def serve_index() -> FileResponse:
        return FileResponse(frontend_dir / "index.html")

    @app.get("/quiz-ui", include_in_schema=False)
    def serve_quiz_ui() -> FileResponse:
        return FileResponse(frontend_dir / "quiz.html")


@app.get("/health")
def health_check() -> JSONResponse:
    return JSONResponse({"status": "ok"})

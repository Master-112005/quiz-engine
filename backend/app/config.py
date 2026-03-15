import os
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[1]
load_dotenv(BASE_DIR / ".env")


class Settings:
    def __init__(self) -> None:
        self.llm_api_key = os.getenv("LLM_API_KEY", "")
        self.database_url = os.getenv("DATABASE_URL", "sqlite:///quiz.db")
        self.llm_model = os.getenv("LLM_MODEL", "gpt-4o-mini")
        self.llm_base_url = os.getenv("LLM_BASE_URL", "").strip() or None

    @property
    def resolved_database_url(self) -> str:
        if self.database_url.startswith("sqlite:///") and not self.database_url.startswith(
            "sqlite:////"
        ):
            db_name = self.database_url.replace("sqlite:///", "", 1)
            db_path = (BASE_DIR / db_name).resolve()
            return f"sqlite:///{db_path.as_posix()}"
        return self.database_url

    @property
    def pdf_storage_dir(self) -> Path:
        return BASE_DIR / "data" / "pdfs"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

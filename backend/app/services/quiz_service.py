import json
import logging
import re
from typing import Any, Dict, List

from openai import OpenAI
from sqlalchemy.orm import Session

from app import models
from app.config import settings
from app.utils.prompts import QUIZ_SYSTEM_PROMPT, build_quiz_prompt

logger = logging.getLogger(__name__)


class QuizService:
    def __init__(self) -> None:
        self.model = settings.llm_model
        self.base_url = settings.llm_base_url

        # Support OpenAI-compatible providers (e.g., Groq) without changing core flow.
        if not self.base_url and settings.llm_api_key.startswith("gsk_"):
            self.base_url = "https://api.groq.com/openai/v1"
            if settings.llm_model == "gpt-4o-mini":
                self.model = "llama-3.3-70b-versatile"

        self.client = (
            OpenAI(api_key=settings.llm_api_key, base_url=self.base_url)
            if settings.llm_api_key
            else None
        )

    def generate_and_store_for_chunk(self, db: Session, chunk: models.Chunk) -> List[models.Question]:
        source_chunk_id = f"SRC_{chunk.source_id:03d}_CH_{chunk.id:03d}"

        generated_items = self._generate_questions(chunk.chunk_text, source_chunk_id)

        stored_questions: List[models.Question] = []

        for item in generated_items:
            normalized = self._normalize_question(item)

            question = models.Question(
                chunk_id=chunk.id,
                question=normalized["question"],
                type=normalized["type"],
                options=normalized["options"],
                correct_answer=normalized["answer"],
                difficulty=normalized["difficulty"],
            )

            db.add(question)
            stored_questions.append(question)

        db.commit()

        for question in stored_questions:
            db.refresh(question)

        return stored_questions

    def _generate_questions(self, chunk_text: str, source_chunk_id: str) -> List[Dict[str, Any]]:
        if self.client:
            try:
                prompt = build_quiz_prompt(
                    chunk_text=chunk_text,
                    source_chunk_id=source_chunk_id,
                )

                response = self.client.chat.completions.create(
                    model=self.model,
                    temperature=0.2,
                    messages=[
                        {"role": "system", "content": QUIZ_SYSTEM_PROMPT},
                        {"role": "user", "content": prompt},
                    ],
                )

                content = response.choices[0].message.content or ""
                if not content.strip():
                    raise ValueError("Empty LLM response")

                parsed = self._parse_json(content)
                questions = parsed.get("questions", [])

                if isinstance(questions, list) and questions:
                    return questions[:3]

            except Exception as exc:
                logger.exception("LLM generation failed, using fallback. Error: %s", exc)

        return self._fallback_questions(chunk_text, source_chunk_id)

    @staticmethod
    def _parse_json(content: str) -> Dict[str, Any]:
        text = content.strip()

        if text.startswith("```"):
            text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.IGNORECASE)
            text = re.sub(r"\s*```$", "", text)

        try:
            parsed = json.loads(text)
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            match = re.search(r"\{.*\}", text, flags=re.DOTALL)
            if match:
                parsed = json.loads(match.group(0))
                if isinstance(parsed, dict):
                    return parsed

        raise ValueError("LLM response is not a valid JSON object")

    def _normalize_question(self, item: Dict[str, Any]) -> Dict[str, Any]:
        raw_type = str(item.get("type", "MCQ")).strip().lower()

        type_map = {
            "mcq": "MCQ",
            "multiple choice": "MCQ",
            "true/false": "True/False",
            "true false": "True/False",
            "fill in the blank": "Fill in the blank",
            "fill": "Fill in the blank",
        }

        question_type = type_map.get(raw_type, "MCQ")

        question_text = str(item.get("question", "")).strip()
        if not question_text:
            question_text = "What is the key idea from this chunk?"

        options = item.get("options") or []
        if not isinstance(options, list):
            options = []

        options = [str(option).strip() for option in options if str(option).strip()]

        if question_type == "MCQ":
            while len(options) < 4:
                options.append(f"Option {len(options) + 1}")
            options = options[:4]
        elif question_type == "True/False":
            options = ["True", "False"]

        answer = str(item.get("answer") or item.get("correct_answer") or "").strip()
        if not answer:
            answer = options[0] if options else "N/A"

        difficulty = str(item.get("difficulty", "medium")).strip().lower()
        if difficulty not in {"easy", "medium", "hard"}:
            difficulty = "medium"

        return {
            "question": question_text,
            "type": question_type,
            "options": options,
            "answer": answer,
            "difficulty": difficulty,
        }

    def _fallback_questions(self, chunk_text: str, source_chunk_id: str) -> List[Dict[str, Any]]:
        short_summary = " ".join(chunk_text.split()[:18]) or "the provided content"

        return [
            {
                "question": "What is the main idea discussed in this chunk?",
                "type": "MCQ",
                "options": [
                    short_summary,
                    "An unrelated historical timeline",
                    "A recipe with ingredients",
                    "A sports match result",
                ],
                "answer": short_summary,
                "difficulty": "easy",
            },
            {
                "question": "True or False: This question is grounded in the provided chunk text.",
                "type": "True/False",
                "options": ["True", "False"],
                "answer": "True",
                "difficulty": "medium",
            },
            {
                "question": f"Fill in the blank: The source chunk id is {source_chunk_id.replace('_', ' ')}.",
                "type": "Fill in the blank",
                "options": [],
                "answer": source_chunk_id.replace("_", " "),
                "difficulty": "hard",
            },
        ]

import re
from typing import Dict, List


class ChunkService:
    MIN_WORDS = 200
    TARGET_WORDS = 280
    MAX_WORDS = 380

    @classmethod
    def create_structured_chunks(cls, source_id: int, text: str) -> List[Dict[str, str]]:
        chunks = cls._split_into_chunks(text)
        structured_chunks = []
        for idx, chunk_text in enumerate(chunks, start=1):
            structured_chunks.append(
                {
                    "source_id": source_id,
                    "chunk_id": f"SRC_{source_id:03d}_CH_{idx:03d}",
                    "text": chunk_text,
                    "topic": cls._infer_topic(chunk_text),
                }
            )
        return structured_chunks

    @classmethod
    def _split_into_chunks(cls, text: str) -> List[str]:
        normalized = re.sub(r"\s+", " ", text).strip()
        if not normalized:
            return []

        sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", normalized) if s.strip()]
        if not sentences:
            return [normalized]

        chunks: List[str] = []
        current: List[str] = []
        current_count = 0

        for sentence in sentences:
            sentence_words = sentence.split()
            sentence_count = len(sentence_words)

            if sentence_count > cls.MAX_WORDS:
                if current:
                    chunks.append(" ".join(current).strip())
                    current = []
                    current_count = 0
                for i in range(0, sentence_count, cls.TARGET_WORDS):
                    piece = " ".join(sentence_words[i : i + cls.TARGET_WORDS]).strip()
                    if piece:
                        chunks.append(piece)
                continue

            if current_count + sentence_count > cls.MAX_WORDS and current_count >= cls.MIN_WORDS:
                chunks.append(" ".join(current).strip())
                current = [sentence]
                current_count = sentence_count
            else:
                current.append(sentence)
                current_count += sentence_count

        if current:
            chunks.append(" ".join(current).strip())

        if len(chunks) > 1 and len(chunks[-1].split()) < cls.MIN_WORDS:
            chunks[-2] = f"{chunks[-2]} {chunks[-1]}".strip()
            chunks.pop()

        return chunks

    @staticmethod
    def _infer_topic(chunk_text: str) -> str:
        first_sentence = re.split(r"(?<=[.!?])\s+", chunk_text.strip())[0]
        words = re.findall(r"\b[\w'-]+\b", first_sentence)
        if not words:
            return "General Topic"
        return " ".join(words[:8])

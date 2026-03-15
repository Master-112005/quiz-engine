QUIZ_SYSTEM_PROMPT = """
You are an expert educational assessment generator.
Create accurate quiz questions grounded only in the provided source chunk.
Always return valid JSON and no extra commentary.
""".strip()


def build_quiz_prompt(chunk_text: str, source_chunk_id: str) -> str:
    return f"""
Read the content in SOURCE_CHUNK_TEXT and generate exactly 3 quiz questions:
1) one MCQ
2) one True/False
3) one Fill in the blank

Rules:
- Questions must be answerable from the chunk only.
- Include an appropriate difficulty for each question: easy, medium, or hard.
- Include the correct answer.
- Return JSON only in this schema:
{{
  "source_chunk_id": "{source_chunk_id}",
  "questions": [
    {{
      "question": "...",
      "type": "MCQ",
      "options": ["...", "...", "...", "..."],
      "answer": "...",
      "difficulty": "easy"
    }},
    {{
      "question": "...",
      "type": "True/False",
      "options": ["True", "False"],
      "answer": "True",
      "difficulty": "medium"
    }},
    {{
      "question": "...",
      "type": "Fill in the blank",
      "options": [],
      "answer": "...",
      "difficulty": "hard"
    }}
  ]
}}

SOURCE_CHUNK_ID: {source_chunk_id}
SOURCE_CHUNK_TEXT:
{chunk_text}
""".strip()

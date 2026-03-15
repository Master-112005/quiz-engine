import re
from pathlib import Path

import pdfplumber
from fastapi import UploadFile


class PDFService:
    @staticmethod
    async def save_upload_file(upload_file: UploadFile, destination_dir: Path) -> Path:
        destination_dir.mkdir(parents=True, exist_ok=True)
        filename = upload_file.filename or "uploaded.pdf"
        target_path = destination_dir / filename

        file_bytes = await upload_file.read()
        target_path.write_bytes(file_bytes)
        await upload_file.seek(0)
        return target_path

    @staticmethod
    def extract_text(file_path: Path) -> str:
        page_texts = []
        with pdfplumber.open(str(file_path)) as pdf:
            for page in pdf.pages:
                extracted = page.extract_text() or ""
                if extracted.strip():
                    page_texts.append(extracted)
        return PDFService.clean_text("\n".join(page_texts))

    @staticmethod
    def clean_text(text: str) -> str:
        text = re.sub(r"-\s*\n", "", text)
        text = re.sub(r"\r\n?", "\n", text)
        text = re.sub(r"\n{2,}", "\n", text)
        text = re.sub(r"[ \t]{2,}", " ", text)
        return text.strip()

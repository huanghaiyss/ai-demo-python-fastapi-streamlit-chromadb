import re
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path

from pypdf import PdfReader


@dataclass(frozen=True)
class TextSection:
    text: str
    page: int | None = None


def parse_document(filename: str, content: bytes) -> list[TextSection]:
    suffix = Path(filename).suffix.lower()
    if suffix in {".md", ".markdown"}:
        text = content.decode("utf-8-sig")
        return [TextSection(text=normalize_text(text))]
    if suffix == ".pdf":
        reader = PdfReader(BytesIO(content))
        sections = [
            TextSection(text=normalize_text(page.extract_text() or ""), page=index)
            for index, page in enumerate(reader.pages, start=1)
        ]
        return [section for section in sections if section.text]
    raise ValueError("仅支持 Markdown（.md/.markdown）和 PDF（.pdf）文件")


def normalize_text(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def split_text(text: str, chunk_size: int, overlap: int) -> list[str]:
    if not text:
        return []
    if overlap >= chunk_size:
        raise ValueError("chunk_overlap 必须小于 chunk_size")

    chunks: list[str] = []
    start = 0
    while start < len(text):
        hard_end = min(start + chunk_size, len(text))
        end = hard_end
        if hard_end < len(text):
            candidates = [
                text.rfind(marker, start + chunk_size // 2, hard_end)
                for marker in ("\n\n", "\n", "。", "；", "！", "？")
            ]
            best = max(candidates)
            if best > start:
                end = best + 1
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= len(text):
            break
        start = max(end - overlap, start + 1)
    return chunks


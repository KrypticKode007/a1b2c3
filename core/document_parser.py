import csv
from pathlib import Path
from typing import List, Dict

def parse_document(file_path: str, chunk_size: int = 800, overlap: int = 120) -> List[Dict]:
    """
    Extracts text with source citations from PDF, DOCX, CSV, and TXT/MD files
    optimized for 8GB RAM local embedding models (e.g., nomic-embed-text).
    """
    path = Path(file_path)
    ext = path.suffix.lower()
    raw_sections = []

    if ext == ".pdf":
        import pypdf
        reader = pypdf.PdfReader(str(path))
        for page_num, page in enumerate(reader.pages, start=1):
            text = page.extract_text() or ""
            if text.strip():
                raw_sections.append((f"Page {page_num}", text))

    elif ext == ".docx":
        import docx
        doc = docx.Document(str(path))
        full_text = "\n".join(p.text for p in doc.paragraphs if p.text.strip())
        raw_sections.append(("Document Body", full_text))

    elif ext == ".csv":
        with open(path, newline="", encoding="utf-8", errors="ignore") as f:
            reader = csv.reader(f)
            headers = next(reader, [])
            for row_idx, row in enumerate(reader, start=2):
                row_str = " | ".join(f"{h}: {v}" for h, v in zip(headers, row))
                raw_sections.append((f"Row {row_idx}", row_str))

    elif ext in {".txt", ".md", ".py", ".json"}:
        text = path.read_text(encoding="utf-8", errors="ignore")
        raw_sections.append(("File Content", text))

    chunks = []
    for location, text in raw_sections:
        start = 0
        while start < len(text):
            end = start + chunk_size
            snippet = text[start:end].strip()
            if snippet:
                chunks.append({
                    "source": path.name,
                    "location": location,
                    "content": f"[{path.name} | {location}]\n{snippet}"
                })
            start += chunk_size - overlap

    return chunks

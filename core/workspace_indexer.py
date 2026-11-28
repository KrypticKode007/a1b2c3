import os
from typing import Any, Callable, Dict
from core.document_parser import parse_document

ALLOWED_EXTS = {".md", ".txt", ".py", ".json", ".sh", ".pdf", ".docx", ".csv"}

class LocalWorkspaceIndexer:
    """Indexes local notes, code, and business documents (PDF, DOCX, CSV) into ACT-R memory and Graph-RAG with low RAM overhead."""

    def __init__(self, store_actr_fn: Callable[[str], None], ingest_triple_fn: Callable[[str, str, str], None]):
        self.store_actr = store_actr_fn
        self.ingest_triple = ingest_triple_fn

    def index_directory(
        self,
        root_path: str,
        max_files: int = 40,
        max_chars: int = 800,
        max_chunks_per_file: int = 8,
    ) -> Dict[str, Any]:
        target = os.path.expanduser(root_path)
        if not os.path.isdir(target):
            return {"ok": False, "error": f"Directory not found: {target}"}

        indexed = 0
        chunks_stored = 0
        for dirpath, dirnames, filenames in os.walk(target):
            dirnames[:] = [d for d in dirnames if not d.startswith(".") and d != "__pycache__"]
            for fname in sorted(filenames):
                if indexed >= max_files:
                    break
                ext = os.path.splitext(fname)[1].lower()
                if ext not in ALLOWED_EXTS:
                    continue
                fpath = os.path.join(dirpath, fname)
                try:
                    chunks = parse_document(fpath, chunk_size=max_chars, overlap=120)[:max_chunks_per_file]
                    if not chunks:
                        continue
                    for chunk in chunks:
                        clean_snippet = " ".join(chunk["content"].split())
                        self.store_actr(clean_snippet)
                        chunks_stored += 1
                    self.ingest_triple(
                        fname,
                        "located_in",
                        os.path.basename(os.path.abspath(dirpath)) or "workspace",
                    )
                    indexed += 1
                except Exception:
                    continue
            if indexed >= max_files:
                break

        return {
            "ok": True,
            "directory": target,
            "files_indexed": indexed,
            "chunks_stored": chunks_stored,
        }

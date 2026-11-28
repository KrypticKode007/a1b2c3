import os
from typing import Any, Callable, Dict

ALLOWED_EXTS = {".md", ".txt", ".py", ".json", ".sh"}

class LocalWorkspaceIndexer:
    """Indexes local notes and code files into ACT-R memory and Graph-RAG with low RAM overhead."""
    def __init__(self, store_actr_fn: Callable[[str], None], ingest_triple_fn: Callable[[str, str, str], None]):
        self.store_actr = store_actr_fn
        self.ingest_triple = ingest_triple_fn

    def index_directory(self, root_path: str, max_files: int = 40, max_chars: int = 600) -> Dict[str, Any]:
        target = os.path.expanduser(root_path)
        if not os.path.isdir(target):
            return {"ok": False, "error": f"Directory not found: {target}"}

        indexed = 0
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
                    with open(fpath, "r", encoding="utf-8", errors="ignore") as f:
                        snippet = " ".join(f.read(max_chars).split())
                    if snippet:
                        self.store_actr(f"File {fname}: {snippet}")
                        self.ingest_triple(fname, "located_in", os.path.basename(os.path.abspath(dirpath)) or "workspace")
                        indexed += 1
                except Exception:
                    continue
            if indexed >= max_files:
                break

        return {"ok": True, "directory": target, "files_indexed": indexed}

from contextlib import closing
import difflib
import hashlib
import json
import math
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

class SemanticVectorMemory:
    def __init__(self, db_path: str, ollama_host: Optional[str] = None, embed_model: str = "nomic-embed-text"):
        self.db_path = db_path
        os.makedirs(os.path.dirname(os.path.abspath(self.db_path)), exist_ok=True)
        host = (ollama_host or os.environ.get("OLLAMA_HOST") or "127.0.0.1:11434").strip()
        self.ollama_url = (host if host.startswith("http") else f"http://{host}").rstrip("/")
        self.embed_model = embed_model
        self.active_backend = "offline-ngram-128d"
        self._lock = threading.RLock()
        with self._lock, closing(sqlite3.connect(self.db_path, timeout=10.0)) as conn, conn:
            conn.execute("PRAGMA journal_mode=WAL;")
            conn.execute(
                "CREATE TABLE IF NOT EXISTS semantic_chunks ("
                "chunk_id TEXT PRIMARY KEY, source TEXT, content TEXT, "
                "embedding_json TEXT, backend TEXT, updated_at REAL)"
            )

    @staticmethod
    def _tokenize(text: str) -> List[str]:
        return re.findall(r"[a-z0-9_]{2,}", str(text or "").lower())

    def _fallback_embed(self, text: str, dim: int = 128) -> List[float]:
        vec = [0.0] * dim
        tokens = self._tokenize(text)
        clean = " ".join(tokens)
        feats = tokens + [clean[i : i + 3] for i in range(max(0, len(clean) - 2))]
        for feat in feats:
            d = hashlib.blake2b(feat.encode("utf-8"), digest_size=8).digest()
            idx = int.from_bytes(d[:4], "little") % dim
            vec[idx] += 1.0 if (d[4] & 1) == 0 else -1.0
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [round(v / norm, 6) for v in vec]

    def embed_text(self, text: str) -> Tuple[List[float], str]:
        clean = str(text or "").strip()
        if clean and os.environ.get("AUREN_OFFLINE_EMBED") != "1":
            try:
                payload = json.dumps({"model": self.embed_model, "prompt": clean[:4000]}).encode("utf-8")
                req = urllib.request.Request(
                    f"{self.ollama_url}/api/embeddings",
                    data=payload,
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urllib.request.urlopen(req, timeout=2.0) as resp:
                    if resp.status == 200:
                        emb = json.loads(resp.read().decode("utf-8")).get("embedding")
                        if isinstance(emb, list) and emb:
                            norm = math.sqrt(sum(float(x) * float(x) for x in emb)) or 1.0
                            self.active_backend = f"ollama:{self.embed_model} ({len(emb)}d)"
                            return [float(x) / norm for x in emb], self.active_backend
            except Exception:
                pass
        self.active_backend = "offline-ngram-128d"
        return self._fallback_embed(clean), self.active_backend

    def index_text(self, source: str, content: str) -> Dict[str, Any]:
        src = str(source or "note").strip()[:120]
        body = str(content or "").strip()[:4000]
        if not body:
            return {"indexed": False}
        cid = hashlib.sha256(f"{src}:{body}".encode("utf-8")).hexdigest()[:16]
        vec, backend = self.embed_text(body)
        with self._lock, closing(sqlite3.connect(self.db_path, timeout=10.0)) as conn, conn:
            conn.execute(
                "INSERT OR REPLACE INTO semantic_chunks VALUES (?, ?, ?, ?, ?, ?)",
                (cid, src, body, json.dumps(vec), backend, time.time()),
            )
        return {"indexed": True, "chunk_id": cid, "source": src, "backend": backend}

    def hybrid_search(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        q_vec, _ = self.embed_text(query)
        q_toks = set(self._tokenize(query))
        with self._lock, closing(sqlite3.connect(self.db_path, timeout=10.0)) as conn, conn:
            rows = conn.execute("SELECT chunk_id, source, content, embedding_json FROM semantic_chunks").fetchall()
        hits: List[Dict[str, Any]] = []
        for cid, src, body, emb_raw in rows:
            emb = json.loads(emb_raw)
            if len(emb) != len(q_vec):
                emb, _ = self.embed_text(body)
            cos = max(0.0, sum(a * b for a, b in zip(q_vec, emb)))
            d_toks = set(self._tokenize(body))
            lex = (len(q_toks & d_toks) / max(1, len(q_toks))) if q_toks else 0.0
            hits.append({"chunk_id": cid, "source": src, "content": body, "score": round(0.70 * cos + 0.30 * lex, 4)})
        hits.sort(key=lambda x: x["score"], reverse=True)
        return hits[: max(1, int(top_k))]

    def export_chunks(self, limit: int = 50) -> List[Dict[str, Any]]:
        with self._lock, closing(sqlite3.connect(self.db_path, timeout=10.0)) as conn, conn:
            rows = conn.execute(
                "SELECT source, content, updated_at FROM semantic_chunks ORDER BY updated_at DESC LIMIT ?",
                (int(limit),),
            ).fetchall()
        return [{"source": r[0], "content": r[1], "updated_at": r[2]} for r in rows]

class ThermalAwareModelRouter:
    def __init__(self, thermal_guard=None):
        self.thermal_guard = thermal_guard
        self.fast_model = os.environ.get("FAST_MODEL", "llama3.2:1b")
        self.balanced_model = os.environ.get("LLM_MODEL", "llama3.2:3b")
        self.coder_model = os.environ.get("CODER_MODEL", "qwen2.5-coder:3b")

    def route(self, prompt: str, task_type: str = "auto") -> Dict[str, Any]:
        text = str(prompt or "").lower()
        is_code = task_type == "code" or any(
            k in text for k in ("def ", "class ", "python", "cpp", "bug", "test", "patch", "refactor", "sql")
        )
        throttled, ac_power, battery_pct = False, True, 100
        if self.thermal_guard is not None and getattr(self.thermal_guard, "state", None) is not None:
            st = self.thermal_guard.state
            throttled = bool(getattr(st, "throttled", False))
            ac_power = bool(getattr(st, "ac_connected", True))
            battery_pct = int(getattr(st, "battery_pct", 100))

        if throttled or (not ac_power and battery_pct < 25):
            chosen, reason = self.fast_model, f"Power/Thermal Saver ({battery_pct}% {'AC' if ac_power else 'BATT'})"
        elif is_code:
            chosen, reason = self.coder_model, "Coding & AST Reasoning Specialist"
        else:
            chosen, reason = self.balanced_model, f"Balanced Workstation ({battery_pct}% {'AC' if ac_power else 'BATT'})"
        return {
            "selected_model": chosen,
            "task_class": "code" if is_code else "general",
            "reason": reason,
            "throttled": throttled,
            "battery_pct": battery_pct,
        }

class IsolatedSandboxSelfRepair:
    def __init__(self, repo_root: Optional[str] = None, patch_dir: Optional[str] = None):
        self.repo_root = Path(repo_root or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))).resolve()
        self.patch_dir = Path(patch_dir or os.path.expanduser("~/.auren/patches"))
        self.patch_dir.mkdir(parents=True, exist_ok=True)

    def test_and_verify_patch(
        self, rel_target: str, proposed_content: str, test_rel_path: Optional[str] = None
    ) -> Dict[str, Any]:
        target_src = (self.repo_root / rel_target).resolve()
        if not str(target_src).startswith(str(self.repo_root)) or not target_src.is_file():
            return {"verified": False, "error": f"Invalid repo file: {rel_target}"}

        original_content = target_src.read_text(encoding="utf-8")
        with tempfile.TemporaryDirectory(prefix="auren_sandbox_") as tmp:
            sandbox = Path(tmp)
            for sub in ("core", "tests"):
                src_sub = self.repo_root / sub
                if src_sub.is_dir():
                    shutil.copytree(src_sub, sandbox / sub, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
            for root_py in self.repo_root.glob("*.py"):
                shutil.copy2(root_py, sandbox / root_py.name)

            sandbox_target = sandbox / rel_target
            sandbox_target.parent.mkdir(parents=True, exist_ok=True)
            sandbox_target.write_text(proposed_content, encoding="utf-8")

            cmd = [sys.executable, "-m", "pytest", "-q"]
            if test_rel_path and (sandbox / test_rel_path).exists():
                cmd.append(test_rel_path)
            else:
                cmd.extend(["-k", "test_local_first"])

            proc = subprocess.run(cmd, cwd=str(sandbox), capture_output=True, text=True, timeout=30)
            tail = (proc.stdout + "\n" + proc.stderr).strip()[-600:]
            if proc.returncode != 0:
                return {"verified": False, "passed": False, "traceback_tail": tail}

            diff_text = "".join(
                difflib.unified_diff(
                    original_content.splitlines(keepends=True),
                    proposed_content.splitlines(keepends=True),
                    fromfile=f"a/{rel_target}",
                    tofile=f"b/{rel_target}",
                )
            )
            patch_file = self.patch_dir / f"verified_{Path(rel_target).stem}_{int(time.time())}.diff"
            patch_file.write_text(diff_text, encoding="utf-8")
            return {
                "verified": True,
                "passed": True,
                "patch_path": str(patch_file),
                "summary": tail.splitlines()[-1] if tail else "Sandbox tests passed",
            }

class Milestone23EvolutionEngine:
    def __init__(self, bus, thermal_guard=None, workflows=None, auren_dir: Optional[str] = None):
        self.bus = bus
        self.auren_dir = Path(auren_dir or os.path.expanduser("~/.auren"))
        self.auren_dir.mkdir(parents=True, exist_ok=True)
        self.rag = SemanticVectorMemory(db_path=str(self.auren_dir / "auren_semantic_vectors.db"))
        self.router = ThermalAwareModelRouter(thermal_guard=thermal_guard)
        self.sandbox = IsolatedSandboxSelfRepair(patch_dir=str(self.auren_dir / "patches"))
        self.workflows = workflows
        self._lock = threading.RLock()
        self.sync_events = 0
        self.last_sync_summary = "Ready for Mac <-> Android LAN/ADB sync."
        self.rag.index_text(
            "auren_m23",
            "Cross-platform Mac and Android sync, nomic-embed-text Hybrid RAG, isolated pytest sandbox, and thermal model router.",
        )

    def build_sync_bundle(self) -> Dict[str, Any]:
        tasks = self.workflows.get_snapshot().get("tasks", []) if self.workflows is not None else []
        return {
            "platform": sys.platform,
            "timestamp": time.time(),
            "tasks": tasks,
            "semantic_chunks": self.rag.export_chunks(limit=30),
        }

    def ingest_sync_bundle(self, bundle: Dict[str, Any]) -> Dict[str, Any]:
        imported_chunks, imported_tasks = 0, 0
        for ch in bundle.get("semantic_chunks") or []:
            if self.rag.index_text(str(ch.get("source", "peer_sync")), str(ch.get("content", ""))).get("indexed"):
                imported_chunks += 1
        if self.workflows is not None:
            existing = {t.get("title") for t in self.workflows.get_snapshot().get("tasks", [])}
            for t in bundle.get("tasks") or []:
                title = str(t.get("title", "")).strip()
                if title and title not in existing:
                    self.workflows.add_task(title, priority=str(t.get("priority", "NORMAL")))
                    imported_tasks += 1
        with self._lock:
            self.sync_events += 1
            self.last_sync_summary = f"Synced from {bundle.get('platform', 'peer')}: +{imported_chunks} vectors, +{imported_tasks} tasks"
        if self.bus is not None:
            self.bus.publish("m23.peer_synced", "milestone23", {"chunks": imported_chunks, "tasks": imported_tasks})
        return {"status": "SYNCED", "imported_chunks": imported_chunks, "imported_tasks": imported_tasks}

    def get_snapshot(self) -> Dict[str, Any]:
        with self._lock:
            route = self.router.route("Verify python unit test", task_type="code")
            return {
                "platform": sys.platform,
                "rag_backend": self.rag.active_backend,
                "vector_count": len(self.rag.export_chunks(limit=200)),
                "routed_code_model": route["selected_model"],
                "route_reason": route["reason"],
                "sync_events": self.sync_events,
                "last_sync_summary": self.last_sync_summary,
            }

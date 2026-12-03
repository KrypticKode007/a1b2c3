import weakref
import math
import re
from collections import Counter
from typing import Any, Dict, List


def tokenize(text: str) -> List[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def cosine_similarity(tokens_a: List[str], tokens_b: List[str]) -> float:
    if not tokens_a or not tokens_b:
        return 0.0
    ca, cb = Counter(tokens_a), Counter(tokens_b)
    dot = sum(ca[k] * cb[k] for k in ca)
    norm_a = math.sqrt(sum(v * v for v in ca.values()))
    norm_b = math.sqrt(sum(v * v for v in cb.values()))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


def enrich_memories_with_semantics(
    query_text: str,
    memories: List[Dict[str, Any]],
    semantic_weight: float = 2.0,
) -> List[Dict[str, Any]]:
    q_tokens = tokenize(query_text)
    enriched: List[Dict[str, Any]] = []
    for mem in memories:
        m_copy = dict(mem)
        m_tokens = tokenize(str(mem.get("text", "")))
        sim = cosine_similarity(q_tokens, m_tokens)
        base_weights = list(mem.get("associative_weights") or [])
        base_weights.append(round(sim * semantic_weight, 4))
        m_copy["associative_weights"] = base_weights
        m_copy["semantic_similarity"] = round(sim, 4)
        enriched.append(m_copy)
    return enriched


# --- AUREN v6.0.0 SQLITE WAL + ACT-R ENGINE ---
import array
import json
import math
import os
import sqlite3
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple


class HolonomicSQLiteMemory:
    def __init__(
        self,
        db_path: str = "~/.auren/holonomic_ledger.db",
        legacy_json_path: str = "~/.auren/temporal_ledger.json",
        decay_d: float = 0.5,
        context_weight: float = 1.0,
    ):
        self.db_path = Path(os.path.expanduser(db_path))
        self.legacy_json_path = Path(os.path.expanduser(legacy_json_path))
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.decay_d = decay_d
        self.context_weight = context_weight

        self.conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        weakref.finalize(self, self.conn.close)
        self.conn.execute("PRAGMA journal_mode=WAL;")
        self.conn.execute("PRAGMA synchronous=NORMAL;")
        self.conn.execute("PRAGMA temp_store=MEMORY;")
        self._init_schema()
        self._migrate_legacy_json()

    def _init_schema(self) -> None:
        with self.conn:
            self.conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS memories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    content TEXT NOT NULL,
                    role TEXT DEFAULT 'episodic',
                    embedding BLOB NOT NULL,
                    created_at REAL NOT NULL
                );
                CREATE TABLE IF NOT EXISTS access_log (
                    memory_id INTEGER NOT NULL,
                    accessed_at REAL NOT NULL,
                    FOREIGN KEY (memory_id) REFERENCES memories(id) ON DELETE CASCADE
                );
                CREATE INDEX IF NOT EXISTS idx_access_memory_id ON access_log(memory_id);
                """
            )

    @staticmethod
    def _pack_vec(vec: List[float]) -> bytes:
        norm = math.sqrt(sum(x * x for x in vec)) or 1.0
        normalized = [x / norm for x in vec]
        return array.array("f", normalized).tobytes()

    @staticmethod
    def _unpack_vec(blob: bytes) -> array.array:
        arr = array.array("f")
        arr.frombytes(blob)
        return arr

    @staticmethod
    def _dot(a: array.array, b: array.array) -> float:
        return sum(x * y for x, y in zip(a, b))

    def _migrate_legacy_json(self) -> None:
        if not self.legacy_json_path.exists():
            return
        try:
            data = json.loads(self.legacy_json_path.read_text(encoding="utf-8"))
            entries = data if isinstance(data, list) else data.get("memories", [])
            for item in entries:
                content = item.get("content") or item.get("text", "")
                emb = item.get("embedding", [0.0] * 64)
                ts = float(item.get("timestamp", time.time()))
                if content:
                    self.store(content=content, embedding=emb, timestamp=ts)
            self.legacy_json_path.rename(self.legacy_json_path.with_suffix(".json.migrated"))
        except Exception as exc:
            print(f"[Memory Migration Warning] Skipped legacy JSON: {exc}")

    def store(self, content: str, embedding: List[float], role: str = "episodic", timestamp: Optional[float] = None) -> int:
        now = timestamp or time.time()
        blob = self._pack_vec(embedding)
        with self.conn:
            cur = self.conn.execute(
                "INSERT INTO memories (content, role, embedding, created_at) VALUES (?, ?, ?, ?)",
                (content, role, blob, now),
            )
            mem_id = cur.lastrowid
            self.conn.execute("INSERT INTO access_log (memory_id, accessed_at) VALUES (?, ?)", (mem_id, now))
        return mem_id

    def retrieve_actr(self, query_embedding: List[float], top_k: int = 5, reinforce: bool = True) -> List[Dict]:
        now = time.time()
        q_vec = self._unpack_vec(self._pack_vec(query_embedding))
        rows = self.conn.execute("SELECT id, content, role, embedding FROM memories").fetchall()
        access_rows = self.conn.execute("SELECT memory_id, accessed_at FROM access_log").fetchall()

        access_map: Dict[int, List[float]] = {}
        for mem_id, ts in access_rows:
            access_map.setdefault(mem_id, []).append(ts)

        scored: List[Tuple[float, Dict]] = []
        for mem_id, content, role, blob in rows:
            m_vec = self._unpack_vec(blob)
            sim = self._dot(q_vec, m_vec) if len(q_vec) == len(m_vec) else 0.0
            timestamps = access_map.get(mem_id, [now - 1.0])
            base_sum = sum(max(now - t_ij, 0.05) ** (-self.decay_d) for t_ij in timestamps)
            base_level = math.log(max(base_sum, 1e-9))
            activation = base_level + (self.context_weight * sim)
            scored.append((activation, {"id": mem_id, "content": content, "role": role, "activation": round(activation, 4), "similarity": round(sim, 4)}))

        scored.sort(key=lambda x: x[0], reverse=True)
        top_results = [item for _, item in scored[:top_k]]
        if reinforce and top_results:
            with self.conn:
                self.conn.executemany("INSERT INTO access_log (memory_id, accessed_at) VALUES (?, ?)", [(r["id"], now) for r in top_results])
        return top_results

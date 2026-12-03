import weakref
import hashlib, json, math, re, sqlite3, time
from typing import Any, Dict, List, Tuple

class SemanticMemoryEngine:
    def __init__(self, db_path: str = "auren_semantic_memory.db", dim: int = 128):
        self.db_path = db_path
        self.dim = dim
        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        weakref.finalize(self, self.conn.close)
        weakref.finalize(self, self.conn.close)
        self.conn.execute("PRAGMA journal_mode=WAL;")
        self.conn.execute("PRAGMA synchronous=NORMAL;")
        self.conn.execute(
            "CREATE TABLE IF NOT EXISTS memories ("
            "id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL, kind TEXT, content TEXT, vec TEXT, meta TEXT)"
        )
        self.conn.commit()
        self._cache: List[Tuple[str, str, Tuple[float, ...]]] = list()
        for kind, content, v_raw in self.conn.execute("SELECT kind, content, vec FROM memories ORDER BY id DESC LIMIT 500").fetchall():
            self._cache.append((kind, content, tuple(json.loads(v_raw))))

    def _embed(self, text: str) -> Tuple[float, ...]:
        vec = list(0.0 for _ in range(self.dim))
        for tok in re.findall(r"[a-z0-9]{2,}", text.lower()):
            h = int(hashlib.sha256(tok.encode()).hexdigest(), 16)
            idx = h % self.dim
            sign = 1.0 if ((h >> 8) & 1) == 0 else -1.0
            vec.__setitem__(idx, vec.__getitem__(idx) + sign)
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return tuple(round(v / norm, 5) for v in vec)

    def store(self, content: str, kind: str = "episodic", meta: Dict[str, Any] = None):
        vec = self._embed(content)
        self.conn.execute(
            "INSERT INTO memories (ts, kind, content, vec, meta) VALUES (?, ?, ?, ?, ?)",
            (time.time(), kind, content, json.dumps(vec), json.dumps(meta or dict(), default=str))
        )
        self.conn.commit()
        self._cache.insert(0, (kind, content, vec))
        if len(self._cache) > 500:
            self._cache.pop()

    def recall(self, query: str, top_k: int = 3) -> List[Tuple[float, str, str]]:
        q_vec = self._embed(query)
        scored = list(
            (round(sum(a * b for a, b in zip(q_vec, m_vec)), 4), kind, content)
            for kind, content, m_vec in self._cache
        )
        scored.sort(key=lambda x: x.__getitem__(0), reverse=True)
        return scored[:top_k]

    def close(self):
        try:
            self.conn.close()
        except Exception:
            pass

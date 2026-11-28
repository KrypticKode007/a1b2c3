import hashlib, json, math, re, sqlite3, time
from typing import Any, Dict, List, Tuple

class SemanticMemoryEngine:
    def __init__(self, db_path: str = "auren_semantic_memory.db", dim: int = 128):
        self.db_path = db_path
        self.dim = dim
        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self.conn.execute(
            "CREATE TABLE IF NOT EXISTS memories ("
            "id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL, kind TEXT, content TEXT, vec TEXT, meta TEXT)"
        )
        self.conn.commit()

    def _embed(self, text: str) -> List[float]:
        vec = [0.0] * self.dim
        tokens = re.findall(r"[a-z0-9]{2,}", text.lower())
        for tok in tokens:
            h = int(hashlib.sha256(tok.encode()).hexdigest(), 16)
            idx = h % self.dim
            sign = 1.0 if ((h >> 8) & 1) == 0 else -1.0
            vec[idx] += sign
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [round(v / norm, 5) for v in vec]

    def store(self, content: str, kind: str = "episodic", meta: Dict[str, Any] = None):
        vec = self._embed(content)
        self.conn.execute(
            "INSERT INTO memories (ts, kind, content, vec, meta) VALUES (?, ?, ?, ?, ?)",
            (time.time(), kind, content, json.dumps(vec), json.dumps(meta or {}, default=str))
        )
        self.conn.commit()

    def recall(self, query: str, top_k: int = 3) -> List[Tuple[float, str, str]]:
        q_vec = self._embed(query)
        rows = self.conn.execute("SELECT kind, content, vec FROM memories ORDER BY id DESC LIMIT 500").fetchall()
        scored = []
        for kind, content, v_raw in rows:
            m_vec = json.loads(v_raw)
            sim = sum(a * b for a, b in zip(q_vec, m_vec))
            scored.append((round(sim, 4), kind, content))
        scored.sort(key=lambda x: x, reverse=True)
        return scored[:top_k]

    def close(self):
        try:
            self.conn.close()
        except Exception:
            pass

import weakref
import math
import sqlite3
import time
import numpy as np

class CognitiveMemoryStore:
    def __init__(self, db_path="auren_semantic_memory.db"):
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        weakref.finalize(self, self.conn.close)
        weakref.finalize(self, self.conn.close)
        self._init_table()

    def _init_table(self):
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS memories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                content TEXT NOT NULL,
                embedding BLOB NOT NULL,
                last_accessed_ts REAL NOT NULL,
                access_count INTEGER DEFAULT 1
            )
        """)
        self.conn.commit()

    def retrieve_top_k(self, query_vec: np.ndarray, k: int = 5, decay_lambda: float = 0.01):
        """Ranks memories using: Similarity + Recency Decay + Frequency Boost."""
        cursor = self.conn.execute(
            "SELECT id, content, embedding, last_accessed_ts, access_count FROM memories"
        )
        rows = cursor.fetchall()
        if not rows:
            return []

        now = time.time()
        max_access = max(r[4] for r in rows) or 1
        scored_memories = []

        for mem_id, content, emb_blob, last_ts, access_count in rows:
            mem_vec = np.frombuffer(emb_blob, dtype=np.float32)
            if mem_vec.shape != query_vec.shape:
                continue
            sim = float(np.dot(query_vec, mem_vec) / (np.linalg.norm(query_vec) * np.linalg.norm(mem_vec) + 1e-8))
            hours_elapsed = max(0.0, (now - last_ts) / 3600.0)
            recency = math.exp(-decay_lambda * hours_elapsed)
            freq = math.log(1 + access_count) / math.log(1 + max_access)

            total_score = (0.60 * sim) + (0.25 * recency) + (0.15 * freq)
            scored_memories.append((total_score, mem_id, content))

        scored_memories.sort(key=lambda x: x[0], reverse=True)
        top_results = scored_memories[:k]

        for _, mem_id, _ in top_results:
            self.conn.execute(
                "UPDATE memories SET last_accessed_ts = ?, access_count = access_count + 1 WHERE id = ?",
                (now, mem_id)
            )
        self.conn.commit()
        return top_results

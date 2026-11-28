nano core/memory_ranker.py
nano tests/test_evolution_gate.py
import math
import sqlite3
import time
import numpy as np

class CognitiveMemoryStore:
    def __init__(self, db_path="auren_semantic_memory.db"):
        self.conn = sqlite3.connect(db_path)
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
            
            # 1. Cosine Similarity (0.0 to 1.0)
            sim = float(np.dot(query_vec, mem_vec) / (np.linalg.norm(query_vec) * np.linalg.norm(mem_vec) + 1e-8))
            
            # 2. Exponential Recency Decay (hours elapsed)
            hours_elapsed = max(0.0, (now - last_ts) / 3600.0)
            recency = math.exp(-decay_lambda * hours_elapsed)
            
            # 3. Logarithmic Frequency Boost
            freq = math.log(1 + access_count) / math.log(1 + max_access)

            # Weighted composite score
            total_score = (0.60 * sim) + (0.25 * recency) + (0.15 * freq)
            scored_memories.append((total_score, mem_id, content))

        scored_memories.sort(key=lambda x: x[0], reverse=True)
        top_results = scored_memories[:k]

        # Reinforce retrieved memories in SQLite
        for _, mem_id, _ in top_results:
            self.conn.execute(
                "UPDATE memories SET last_accessed_ts = ?, access_count = access_count + 1 WHERE id = ?",
                (now, mem_id)
            )
        self.conn.commit()
        return top_results
import time
import numpy as np
import pytest
from memory_ranker import CognitiveMemoryStore

# Golden dataset of expected memory IDs for known queries
GOLDEN_QUERIES = [
    {"query_vec": np.ones(384, dtype=np.float32), "expected_id": 1},
]

MAX_LATENCY_MS = 150.0
MIN_RECALL_AT_5 = 0.80

@pytest.fixture
def temp_memory_store(tmp_path):
    db_file = tmp_path / "test_mem.db"
    store = CognitiveMemoryStore(str(db_file))
    vec = np.ones(384, dtype=np.float32).tobytes()
    store.conn.execute(
        "INSERT INTO memories (content, embedding, last_accessed_ts, access_count) VALUES (?, ?, ?, ?)",
        ("Test core fact", vec, time.time(), 5)
    )
    store.conn.commit()
    return store

def test_retrieval_latency_gate(temp_memory_store):
    """Fails candidate config if memory lookup exceeds latency budget."""
    query = np.ones(384, dtype=np.float32)
    start = time.perf_counter()
    temp_memory_store.retrieve_top_k(query, k=5)
    elapsed_ms = (time.perf_counter() - start) * 1000.0
    
    assert elapsed_ms < MAX_LATENCY_MS, f"Latency {elapsed_ms:.2f}ms exceeded {MAX_LATENCY_MS}ms gate"

def test_memory_recall_accuracy(temp_memory_store):
    """Fails candidate config if tuning parameters degrade Recall@5."""
    hits = 0
    for item in GOLDEN_QUERIES:
        results = temp_memory_store.retrieve_top_k(item["query_vec"], k=5, decay_lambda=0.01)
        retrieved_ids = [r[1] for r in results]
        if item["expected_id"] in retrieved_ids:
            hits += 1

    recall = hits / len(GOLDEN_QUERIES)
    assert recall >= MIN_RECALL_AT_5, f"Recall@5 ({recall:.2f}) fell below baseline ({MIN_RECALL_AT_5})"


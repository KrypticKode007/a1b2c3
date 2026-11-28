import time
import numpy as np
import pytest
from core.memory_ranker import CognitiveMemoryStore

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

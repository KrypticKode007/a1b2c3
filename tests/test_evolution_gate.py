import asyncio
import statistics
import time
import numpy as np
import pytest
from core.memory_ranker import CognitiveMemoryStore
from core.audio_pipeline import StreamingVoicePipeline
from audio_module import SileroVADMonitor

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
    for _ in range(5):
        temp_memory_store.retrieve_top_k(query, k=5)
    samples_ms = []
    for _ in range(25):
        start = time.perf_counter()
        temp_memory_store.retrieve_top_k(query, k=5)
        samples_ms.append((time.perf_counter() - start) * 1000.0)
    median_ms = statistics.median(samples_ms)
    assert median_ms < MAX_LATENCY_MS, f"Median latency {median_ms:.2f}ms exceeded {MAX_LATENCY_MS}ms gate"

def test_memory_recall_accuracy(temp_memory_store):
    """Checks Recall@5 across independent queries and distractor memories."""
    golden_queries = []
    for index in range(5):
        query_vec = np.zeros(384, dtype=np.float32)
        query_vec[index] = 1.0
        cursor = temp_memory_store.conn.execute(
            "INSERT INTO memories (content, embedding, last_accessed_ts, access_count) "
            "VALUES (?, ?, ?, ?)",
            (f"Golden memory {index}", query_vec.tobytes(), time.time(), 5),
        )
        golden_queries.append({"query_vec": query_vec, "expected_id": cursor.lastrowid})
    for index in range(30):
        distractor = np.zeros(384, dtype=np.float32)
        distractor[100 + index] = 1.0
        temp_memory_store.conn.execute(
            "INSERT INTO memories (content, embedding, last_accessed_ts, access_count) "
            "VALUES (?, ?, ?, ?)",
            (f"Distractor {index}", distractor.tobytes(), time.time(), 5),
        )
    temp_memory_store.conn.commit()

    hits = 0
    for item in golden_queries:
        results = temp_memory_store.retrieve_top_k(item["query_vec"], k=5, decay_lambda=0.01)
        retrieved_ids = [r[1] for r in results]
        if item["expected_id"] in retrieved_ids:
            hits += 1
    recall = hits / len(golden_queries)
    assert recall >= MIN_RECALL_AT_5, f"Recall@5 ({recall:.2f}) fell below baseline ({MIN_RECALL_AT_5})"

def test_barge_in_queue_flush():
    """Verifies interrupt_barge_in clears queued sentences immediately."""
    async def _run():
        pipe = StreamingVoicePipeline()
        await pipe.tts_queue.put("Sentence one.")
        await pipe.tts_queue.put("Sentence two.")
        pipe.is_speaking = True
        await pipe.interrupt_barge_in()
        assert pipe.tts_queue.empty()
        assert pipe.is_speaking is False
    asyncio.run(_run())

def test_vad_silence_vs_speech():
    """Verifies SileroVADMonitor distinguishes silence from active speech frames."""
    class DummySensory:
        speech_detected = False
    vad = SileroVADMonitor(DummySensory())
    silence_score = vad.score_chunk(np.zeros(512, dtype=np.float32))
    loud_score = vad.score_chunk(np.full(512, 0.25, dtype=np.float32))
    assert loud_score > silence_score

def test_unified_embed_and_benchmark_telemetry(tmp_path, monkeypatch):
    """Verifies offline embedding fallback and benchmark telemetry logging in CI."""
    import auren_unified
    from auren_unified import UnifiedAurenSystem

    monkeypatch.chdir(tmp_path)
    app = UnifiedAurenSystem(
        voice_enabled=False,
        vision_enabled=False,
        db_path=str(tmp_path / "tel.db"),
        mem_path=str(tmp_path / "mem.db"),
        self_model_path=str(tmp_path / "self-model.db"),
    )

    def ollama_unavailable(*args, **kwargs):
        raise OSError("Ollama not running")

    monkeypatch.setattr(auren_unified.urllib.request, "urlopen", ollama_unavailable)
    app.llm_client = None
    vec = app._embed_text("Verify telemetry pipeline")
    assert vec.shape == (384,)
    assert app.last_embed_mode == "offline_hash"
    assert app.last_embed_error == "Ollama not running"
    reply = app._respond("Ping benchmark check")
    assert isinstance(reply, str) and len(reply) > 0
    assert len(app.turn_latencies_ms) == 1
    app.shutdown()

def test_hands_free_and_vision_episode_bridge(tmp_path, monkeypatch):
    """Verifies hands-free utterance routing and cooldown-throttled vision ACT-R logging."""
    from auren_unified import UnifiedAurenSystem
    from core.memory_ranker import CognitiveMemoryStore

    monkeypatch.chdir(tmp_path)
    app = UnifiedAurenSystem(
        voice_enabled=False,
        vision_enabled=False,
        db_path=str(tmp_path / "hf_tel.db"),
        mem_path=str(tmp_path / "hf_mem.db"),
        self_model_path=str(tmp_path / "hf_self_model.db"),
    )
    app.actr_memory.conn.close()
    app.actr_memory = CognitiveMemoryStore(db_path=str(tmp_path / "hf_actr.db"))

    # 1. Hands-free turn routing
    out = app.hands_free.process_utterance("Status check")
    assert isinstance(out, str) and len(out) > 0
    assert app.hands_free.turns_completed == 1

    # 2. Vision episode logging + cooldown deduplication
    first = app.record_vision_episode({"face_count": 1, "eyes_detected": 2, "status": "ok"}, cooldown_sec=60.0)
    duplicate = app.record_vision_episode({"face_count": 1, "eyes_detected": 2, "status": "ok"}, cooldown_sec=60.0)
    changed = app.record_vision_episode({"face_count": 2, "eyes_detected": 4, "status": "ok"}, cooldown_sec=60.0)
    assert first is True
    assert duplicate is False
    assert changed is True

    app.actr_memory.conn.close()
    app.shutdown()

def test_macbook_neo_compound_ai_upgrades(tmp_path):
    """Verifies code sandbox verification, workspace indexing, 8GB routing, and MLX JSONL export."""
    from core.code_verifier import SelfVerifyingCodeRunner
    from core.workspace_indexer import LocalWorkspaceIndexer
    from core.specialist_router import SpecialistModelRouter
    from core.mlx_trainer import MLXAdapterExporter

    # 1. Code verifier catches success & errors
    verifier = SelfVerifyingCodeRunner(timeout_sec=3.0)
    ok_res = verifier.run_and_verify("print(6 * 7)")
    bad_res = verifier.run_and_verify("raise ValueError('boom')")
    assert ok_res["verified"] is True and ok_res["stdout"] == "42"
    assert bad_res["verified"] is False and "ValueError" in bad_res["stderr"]

    # 2. Local workspace indexer
    sample_file = tmp_path / "notes.md"
    sample_file.write_text("MacBook Neo A18 Pro runs 4-bit models smoothly.", encoding="utf-8")
    stored, triples = [], []
    indexer = LocalWorkspaceIndexer(stored.append, lambda s, p, o: triples.append((s, p, o)))
    idx_res = indexer.index_directory(str(tmp_path))
    assert idx_res["ok"] is True and idx_res["files_indexed"] == 1
    assert len(stored) == 1 and len(triples) == 1

    # 3. 8GB Specialist router
    router = SpecialistModelRouter()
    assert router.route("Hello Auren")["route"] == "fast_sensory"
    assert router.route("Write a python function to calculate primes")["route"] == "logic_specialist"

    # 4. MLX JSONL exporter
    exporter = MLXAdapterExporter(actr_db_path=str(tmp_path / "missing.db"), out_dir=str(tmp_path / "mlx"))
    exp_res = exporter.export_jsonl()
    assert exp_res["ok"] is True and exp_res["train_examples"] >= 1

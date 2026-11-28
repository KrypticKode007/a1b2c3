import time
from core.semantic_memory import cosine_similarity, enrich_memories_with_semantics, tokenize


def test_cosine_similarity_ranking():
    q = tokenize("calibrate robot motor pitch")
    related = tokenize("robot motor calibration sequence")
    unrelated = tokenize("weather forecast tomorrow")
    assert cosine_similarity(q, related) > cosine_similarity(q, unrelated)


def test_enrich_memories_boosts_semantic_match():
    now = time.time()
    memories = [
        {"text": "favorite coffee order", "timestamps": [now - 1.0], "associative_weights": [0.2]},
        {"text": "uart baudrate 921600 robotics framing", "timestamps": [now - 10.0], "associative_weights": [0.2]},
    ]
    enriched = enrich_memories_with_semantics("check robotics uart framing", memories)
    assert enriched[1]["semantic_similarity"] > enriched[0]["semantic_similarity"]

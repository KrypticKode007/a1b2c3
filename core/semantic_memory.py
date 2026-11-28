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

import hashlib, json, math, re, urllib.request
from typing import Any, Dict, List, Tuple

class HybridGraphRAGEngine:
    def __init__(self, ollama_url: str = "http://localhost:11434/api/embeddings", embed_model: str = "nomic-embed-text"):
        self.ollama_url = ollama_url
        self.embed_model = embed_model
        self.nodes: Dict[str, Dict[str, Any]] = dict()
        self.triples: List[Tuple[str, str, str]] = list()

    def neural_or_trigram_embed(self, text: str, dim: int = 128) -> Tuple[float, ...]:
        try:
            payload = json.dumps(dict(model=self.embed_model, prompt=text)).encode("utf-8")
            req = urllib.request.Request(self.ollama_url, data=payload, headers=dict(Content_Type="application/json"))
            with urllib.request.urlopen(req, timeout=0.4) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                emb = data.get("embedding")
                if emb and len(emb) > 0:
                    norm = math.sqrt(sum(v * v for v in emb)) or 1.0
                    return tuple(round(v / norm, 5) for v in emb[:dim])
        except Exception:
            pass
        vec = list(0.0 for _ in range(dim))
        clean = re.sub(r"[^a-z0-9 ]", " ", text.lower())
        grams = re.findall(r"[a-z0-9]{2,}", clean)
        for i in range(max(len(clean) - 2, 0)):
            grams.append(clean[i:i+3])
        for g in grams:
            h = int(hashlib.blake2b(g.encode(), digest_size=8).hexdigest(), 16)
            idx = h % dim
            vec.__setitem__(idx, vec.__getitem__(idx) + (1.0 if ((h >> 4) & 1) == 0 else -1.0))
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return tuple(round(v / norm, 5) for v in vec)

    def ingest_fact(self, subj: str, pred: str, obj: str):
        self.triples.append((subj, pred, obj))
        for entity in (subj, obj):
            if entity not in self.nodes:
                self.nodes.update({entity: dict(vec=self.neural_or_trigram_embed(entity))})

    def multi_hop_query(self, query: str, max_hops: int = 2) -> Dict[str, Any]:
        q_vec = self.neural_or_trigram_embed(query)
        scored_nodes = list()
        for ent, info in self.nodes.items():
            sim = sum(a * b for a, b in zip(q_vec, info.get("vec")))
            scored_nodes.append((round(sim, 4), ent))
        scored_nodes.sort(key=lambda x: x.__getitem__(0), reverse=True)
        seeds = set(item.__getitem__(1) for item in scored_nodes[:2])
        subgraph = list()
        frontier = set(seeds)
        for _ in range(max_hops):
            next_frontier = set()
            for s, p, o in self.triples:
                if s in frontier or o in frontier:
                    edge = f"{s} --({p})--> {o}"
                    if edge not in subgraph:
                        subgraph.append(edge)
                    next_frontier.add(s)
                    next_frontier.add(o)
            frontier = next_frontier
        return dict(seed_entities=list(seeds), reasoning_paths=subgraph[:10])

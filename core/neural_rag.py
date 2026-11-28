import hashlib, json, math, re, time, urllib.request
from typing import Any, Dict, List, Optional, Tuple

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
        now = time.time()
        for entity in (subj, obj):
            if entity not in self.nodes:
                self.nodes.update({entity: dict(vec=self.neural_or_trigram_embed(entity), last_accessed=now, access_count=1)})
            else:
                self.nodes[entity]["last_accessed"] = now
                self.nodes[entity]["access_count"] = self.nodes[entity].get("access_count", 1) + 1

    def multi_hop_query(self, query: str, max_hops: int = 2, actr_memories: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
        q_vec = self.neural_or_trigram_embed(query)
        now = time.time()
        max_acc = max((info.get("access_count", 1) for info in self.nodes.values()), default=1)
        scored_nodes = list()

        for ent, info in self.nodes.items():
            sim = sum(a * b for a, b in zip(q_vec, info.get("vec")))
            hours = max(0.0, (now - info.get("last_accessed", now)) / 3600.0)
            recency = math.exp(-0.01 * hours)
            freq = math.log(1 + info.get("access_count", 1)) / math.log(1 + max_acc)
            actr_score = (0.65 * sim) + (0.20 * recency) + (0.15 * freq)
            scored_nodes.append((round(actr_score, 4), ent))

        scored_nodes.sort(key=lambda x: x.__getitem__(0), reverse=True)
        seeds = set(item.__getitem__(1) for item in scored_nodes[:2])
        for s in seeds:
            if s in self.nodes:
                self.nodes[s]["last_accessed"] = now
                self.nodes[s]["access_count"] = self.nodes[s].get("access_count", 1) + 1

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

        return dict(
            seed_entities=list(seeds),
            reasoning_paths=subgraph[:10],
            actr_episodic_context=(actr_memories or [])[:3],
        )

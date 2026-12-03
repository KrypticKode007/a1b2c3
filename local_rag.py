import json
import math
import sqlite3
import urllib.request
from pathlib import Path

DB_PATH = Path.home() / ".auren" / "knowledge.db"
EMBED_URL = "http://localhost:11434/api/embeddings"

def init_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS chunks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source TEXT,
            content TEXT,
            embedding TEXT
        )
    """)
    conn.commit()
    return conn

def get_embedding(text: str, model: str = "nomic-embed-text") -> list[float]:
    payload = json.dumps({"model": model, "prompt": text}).encode("utf-8")
    req = urllib.request.Request(EMBED_URL, data=payload, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode("utf-8"))["embedding"]

def cosine_similarity(v1: list[float], v2: list[float]) -> float:
    dot = sum(a * b for a, b in zip(v1, v2))
    norm1 = math.sqrt(sum(a * a for a in v1))
    norm2 = math.sqrt(sum(b * b for b in v2))
    return dot / (norm1 * norm2) if norm1 and norm2 else 0.0

def index_markdown_file(file_path: Path, chunk_size: int = 500):
    conn = init_db()
    text = file_path.read_text(encoding="utf-8")
    chunks = [text[i:i + chunk_size] for i in range(0, len(text), chunk_size)]
    
    for chunk in chunks:
        emb = get_embedding(chunk)
        conn.execute(
            "INSERT INTO chunks (source, content, embedding) VALUES (?, ?, ?)",
            (file_path.name, chunk, json.dumps(emb))
        )
    conn.commit()
    conn.close()
    print(f"Indexed {len(chunks)} chunks from {file_path.name}")

def search_local_docs(query: str, top_k: int = 3) -> list[dict]:
    conn = init_db()
    query_emb = get_embedding(query)
    rows = conn.execute("SELECT id, source, content, embedding FROM chunks").fetchall()
    conn.close()

    scored = []
    for row_id, source, content, emb_json in rows:
        score = cosine_similarity(query_emb, json.loads(emb_json))
        scored.append({"id": row_id, "source": source, "text": content, "score": round(score, 4)})

    scored.sort(key=lambda x: x["score"], reverse=True)
    return scored[:top_k]

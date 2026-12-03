import contextlib
import json, sqlite3, subprocess, resource, multiprocessing
from pathlib import Path
from datetime import datetime, timezone

AUREN_DIR = Path.home() / ".auren"
DB_PATH = AUREN_DIR / "holonomic_ledger.db"
WEIGHTS_PATH = AUREN_DIR / "live_weights.json"
MODELFILE_PATH = AUREN_DIR / "Modelfile.dream"

def _sandbox_verify_weights(weights_dict: dict, conn) -> None:
    resource.setrlimit(resource.RLIMIT_CPU, (5, 5))
    try:
        for layer, matrix in weights_dict.get("lora_deltas", {}).items():
            for row in matrix:
                if any((not isinstance(x, (int, float)) or abs(x) > 5.0) for x in row):
                    conn.send((False, f"Exploding delta in {layer}"))
                    return
        conn.send((True, "OK"))
    except Exception as exc:
        conn.send((False, str(exc)))
    finally:
        conn.close()

class DreamConsolidator:
    def __init__(self, base_model: str = "qwen2.5:0.5b", decay_lambda: float = 0.92):
        self.base_model = base_model
        self.decay_lambda = decay_lambda
        AUREN_DIR.mkdir(parents=True, exist_ok=True)
        with contextlib.closing(sqlite3.connect(DB_PATH)) as conn, conn:
            conn.execute("PRAGMA journal_mode=WAL;")
            conn.execute("""
                CREATE TABLE IF NOT EXISTS episodic_ledger (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT, prompt TEXT,
                    response TEXT, dopamine REAL DEFAULT 0.0, cortisol REAL DEFAULT 0.0,
                    consolidated INTEGER DEFAULT 0
                )
            """)

    def should_dream(self, adenosine: float, charging: bool) -> bool:
        return charging and adenosine >= 0.75

    def fetch_salient_episodes(self, limit: int = 32) -> list[dict]:
        with contextlib.closing(sqlite3.connect(DB_PATH)) as conn, conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute("""
                SELECT id, prompt, response, dopamine, cortisol FROM episodic_ledger
                WHERE consolidated = 0 ORDER BY (ABS(dopamine) + cortisol) DESC LIMIT ?
            """, (limit,)).fetchall()
        return [dict(r) for r in rows]

    def consolidate_lora_weights(self, episodes: list[dict]) -> dict:
        data = json.loads(WEIGHTS_PATH.read_text()) if WEIGHTS_PATH.exists() else {"rank": 4, "lora_deltas": {}, "dream_cycles": 0}
        deltas = data.get("lora_deltas", {})
        for layer, matrix in deltas.items():
            deltas[layer] = [[round(v * self.decay_lambda, 6) if abs(v) > 1e-4 else 0.0 for v in r] for r in matrix]
        data.update({"lora_deltas": deltas, "dream_cycles": data.get("dream_cycles", 0) + 1, "last_dream_utc": datetime.now(timezone.utc).isoformat(), "replayed_episodes": len(episodes)})
        return data

    def export_ollama_modelfile(self, episodes: list[dict]) -> None:
        exemplars = [f'MESSAGE user "{ep["prompt"][:240]}"\nMESSAGE assistant "{ep["response"][:240]}"' for ep in episodes[:6] if ep["dopamine"] > 0.3 and ep["prompt"] and ep["response"]]
        MODELFILE_PATH.write_text(f'FROM {self.base_model}\nPARAMETER temperature 0.4\nSYSTEM "You are Auren, consolidated via circadian replay."\n' + "\n".join(exemplars) + "\n")
        try:
            subprocess.run(["ollama", "create", "auren-consolidated", "-f", str(MODELFILE_PATH)], check=True, timeout=60)
        except Exception:
            pass

    def run_sleep_cycle(self) -> dict:
        episodes = self.fetch_salient_episodes()
        candidate = self.consolidate_lora_weights(episodes)
        parent_conn, child_conn = multiprocessing.get_context("spawn").Pipe(duplex=False)
        proc = multiprocessing.get_context("spawn").Process(target=_sandbox_verify_weights, args=(candidate, child_conn))
        proc.start()
        child_conn.close()
        proc.join(timeout=6)
        if proc.is_alive():
            proc.terminate()
            return {"status": "aborted", "reason": "sandbox_timeout"}
        ok, msg = parent_conn.recv() if parent_conn.poll() else (False, "empty_sandbox_response")
        parent_conn.close()
        if not ok:
            return {"status": "rejected", "reason": msg}
        tmp = WEIGHTS_PATH.with_suffix(".tmp")
        tmp.write_text(json.dumps(candidate, indent=2))
        tmp.replace(WEIGHTS_PATH)
        if episodes:
            with contextlib.closing(sqlite3.connect(DB_PATH)) as conn, conn:
                conn.executemany("UPDATE episodic_ledger SET consolidated = 1 WHERE id = ?", [(e["id"],) for e in episodes])
            self.export_ollama_modelfile(episodes)
        return {"status": "consolidated", "episodes": len(episodes), "cycle": candidate["dream_cycles"]}

if __name__ == "__main__":
    print(json.dumps(DreamConsolidator().run_sleep_cycle(), indent=2))

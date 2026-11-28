import json
import os
import sqlite3
from typing import Any, Dict

class MLXAdapterExporter:
    """Exports high-signal SQLite dialogue/memories into MLX JSONL format for 8GB QLoRA fine-tuning."""
    def __init__(self, actr_db_path: str = "auren_actr_memory.db", out_dir: str = "mlx_data"):
        self.actr_db_path = actr_db_path
        self.out_dir = out_dir

    def export_jsonl(self) -> Dict[str, Any]:
        os.makedirs(self.out_dir, exist_ok=True)
        train_file = os.path.join(self.out_dir, "train.jsonl")
        valid_file = os.path.join(self.out_dir, "valid.jsonl")

        rows = []
        if os.path.exists(self.actr_db_path):
            conn = sqlite3.connect(self.actr_db_path, check_same_thread=False)
            cur = conn.execute("SELECT content FROM memories ORDER BY access_count DESC, last_accessed_ts DESC LIMIT 200")
            rows = [r[0] for r in cur.fetchall() if r and r[0]]
            conn.close()

        if not rows:
            rows = ["User: Status report\nAuren: All v5.1 cognitive systems nominal on MacBook Neo."]

        records = [{"text": f"<|user|>\nRecall context\n<|assistant|>\n{txt}"} for txt in rows]
        split = max(1, int(len(records) * 0.9))
        train_recs = records[:split]
        valid_recs = records[split:] or records[:1]

        with open(train_file, "w", encoding="utf-8") as f:
            for r in train_recs:
                f.write(json.dumps(r) + "\n")
        with open(valid_file, "w", encoding="utf-8") as f:
            for r in valid_recs:
                f.write(json.dumps(r) + "\n")

        cmd = (
            f"python3 -m mlx_lm.lora --model mlx-community/Llama-3.2-3B-Instruct-4bit "
            f"--train --data {self.out_dir} --batch-size 1 --num-layers 8 --max-seq-length 512 --iters 100"
        )
        return {
            "ok": True,
            "train_examples": len(train_recs),
            "valid_examples": len(valid_recs),
            "out_dir": self.out_dir,
            "macbook_neo_8gb_cmd": cmd,
        }

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import asyncio
import json
import statistics
import tempfile
import time
from pathlib import Path

from core.capability_forge import execute_forged_tool
from core.cognitive_organism import EmbodiedCognitiveOrganism
from core.hidden_robotics_bridge import HiddenRoboticsTriad
from core.latent_space import UnifiedLatentSpace
from core.online_neuroplasticity import LiveNeuroplasticityEngine
from core.semantic_memory import HolonomicSQLiteMemory


def bench_sync(fn, iterations: int = 50):
    samples_ms = []
    for _ in range(iterations):
        t0 = time.perf_counter()
        fn()
        samples_ms.append((time.perf_counter() - t0) * 1000.0)
    return {
        "mean_ms": round(statistics.mean(samples_ms), 3),
        "p95_ms": round(sorted(samples_ms)[int(iterations * 0.95) - 1], 3),
        "ops_per_sec": round(1000.0 / max(statistics.mean(samples_ms), 1e-6), 1),
    }


def main():
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)

        # 1. 64D Multimodal Latent Fusion
        ls = UnifiedLatentSpace(dim=64)
        sample_jpeg = b"\xff\xd8\xff\xe0" + (b"\xab\xcd\xef\x12" * 4096)
        b_latent = bench_sync(
            lambda: ls.fuse_modalities(
                vision_bytes=sample_jpeg,
                imu_xyz=(0.2, -0.1, 9.8),
                signal_text="patrol perimeter and verify sensor alignment",
            ),
            iterations=100,
        )

        # 2. Live Rank-4 Hebbian LoRA Plasticity Step
        plasticity = LiveNeuroplasticityEngine(
            weights_path=str(tmp_path / "w.json"),
            modelfile_out=str(tmp_path / "Modelfile"),
            dim=64,
            rank=4,
        )
        vec = [0.125] * 64
        b_lora = bench_sync(lambda: plasticity.hebbian_step(vec, reward=0.85), iterations=100)

        # 3. SQLite WAL + ACT-R Memory Recall (100 episodes)
        mem = HolonomicSQLiteMemory(
            db_path=str(tmp_path / "bench.db"),
            legacy_json_path=str(tmp_path / "none.json"),
        )
        for i in range(100):
            mem.store(f"Telemetry calibration event #{i}", [((i % 7) - 3) * 0.1] * 64)
        b_memory = bench_sync(
            lambda: mem.retrieve_actr([0.1] * 64, top_k=5, reinforce=False),
            iterations=50,
        )

        # 4. COBS UART + ROS 2 UDP Safe Actuation Tick
        triad = HiddenRoboticsTriad()
        b_robotics = bench_sync(lambda: triad.actuate_safe(0.35, 0.05), iterations=100)
        triad.bridge.runtime.shutdown()

        # 5. Process-Isolated rlimit JIT Sandbox Execution
        b_sandbox = bench_sync(
            lambda: execute_forged_tool("def run(a, b): return a * b + 1", payload={"a": 7, "b": 6}),
            iterations=10,
        )

        # 6. Live Hardware Interoception Snapshot
        org = EmbodiedCognitiveOrganism()
        body = org.sense_body()

        report = {
            "hardware_state": {
                "battery_pct": body.battery_pct,
                "is_charging": body.is_charging,
                "cpu_temp_c": body.cpu_temp_c,
                "free_ram_mb": body.free_ram_mb,
                "somatic_mood": body.mood,
            },
            "benchmarks": {
                "64D Multimodal Latent Fusion": b_latent,
                "Hebbian Rank-4 LoRA Update": b_lora,
                "SQLite WAL ACT-R Recall (100 rows)": b_memory,
                "COBS UART + ROS 2 Actuation": b_robotics,
                "Forked rlimit JIT Sandbox": b_sandbox,
            },
        }

        Path("benchmark_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")

        print("\n=== AUREN v8.0.0 EDGE BENCHMARK REPORT ===")
        print(
            f"Device State: Battery={body.battery_pct}% | Temp={body.cpu_temp_c}°C | "
            f"Free RAM={body.free_ram_mb}MB | Mood={body.mood}\n"
        )
        print("| Subsystem | Mean Latency | P95 Latency | Throughput |")
        print("| :--- | :--- | :--- | :--- |")
        for name, stats in report["benchmarks"].items():
            print(f"| {name} | {stats['mean_ms']} ms | {stats['p95_ms']} ms | {stats['ops_per_sec']} ops/s |")
        print("\nSaved full JSON report to benchmark_report.json")


if __name__ == "__main__":
    main()

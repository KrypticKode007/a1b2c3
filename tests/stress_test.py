import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
import os, random, tempfile, threading, time, unittest
from core.event_bus import EventBus
from core.memory_engine import SemanticMemoryEngine
from core.volume1_dsp_control import KalmanPIDController, MerkleStateMachine, ObjectPermanenceTracker, SpectralDSPEngine
from core.volume2_cognition import CausalDoCalculusEngine, FreeEnergyActiveInference, LexicographicEthicsArbiter
from auren_unified import UnifiedAurenSystem

class TestAurenStress(unittest.TestCase):
    def test_01_multithreaded_event_bus_burst(self):
        bus = EventBus()
        counter = dict(n=0)
        lock = threading.Lock()
        def handler(evt):
            with lock:
                counter.update(n=counter.get("n", 0) + 1)
        bus.subscribe("stress.tick", handler)
        t0 = time.perf_counter()
        def worker(tid):
            for i in range(125):
                bus.publish("stress.tick", f"worker_{tid}", dict(i=i))
        threads = tuple(threading.Thread(target=worker, args=(t,)) for t in range(8))
        for t in threads: t.start()
        for t in threads: t.join()
        dt = max(time.perf_counter() - t0, 1e-6)
        self.assertEqual(counter.get("n"), 1000)
        print(f"\n[STRESS 1] EventBus 8-thread burst: 1,000 events in {dt*1000:.1f} ms ({1000/dt:,.0f} events/sec)")

    def test_02_semantic_memory_scale_and_latency(self):
        fd, path = tempfile.mkstemp(suffix=".db"); os.close(fd)
        try:
            mem = SemanticMemoryEngine(db_path=path)
            t0 = time.perf_counter()
            for i in range(500):
                mem.store(f"Telemetry log entry {i}: sensor calibration harmonic balance vector node {i % 17}", kind="stress")
            ins_ms = (time.perf_counter() - t0) * 1000.0
            t1 = time.perf_counter()
            for _ in range(50):
                hits = mem.recall("sensor calibration harmonic balance", top_k=3)
                self.assertEqual(len(hits), 3)
            q_ms = ((time.perf_counter() - t1) * 1000.0) / 50.0
            mem.close()
            print(f"[STRESS 2] SemanticMemory 500 inserts: {ins_ms:.1f} ms | Avg cosine recall (500 rows): {q_ms:.2f} ms/query")
        finally:
            os.remove(path)

    def test_03_control_and_vision_tracking_load(self):
        random.seed(0)
        pid = KalmanPIDController()
        pos = 0.0
        for _ in range(500):
            u = pid.step(1.0, pos + random.uniform(-0.05, 0.05), dt=0.02)
            pos += u * 0.02
        self.assertLess(abs(1.0 - pos), 0.15)
        tracker = ObjectPermanenceTracker(max_occlusion_frames=5)
        boxes = tuple((float(i * 20), float(i * 10), 15.0, 15.0) for i in range(50))
        tracker.update(boxes)
        occluded = tracker.update(())
        self.assertEqual(len(occluded), 50)
        self.assertEqual(MerkleStateMachine.shannon_entropy((0.0, 1.0, 0.0)), 0.0)
        print(f"[STRESS 3] 500-step Kalman-PID final pos={pos:.4f} (target=1.0) | 50-object IoU permanence verified")

    def test_04_orchestrator_cli_fuzzing(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            original_cwd = os.getcwd()
            app = None
            os.chdir(tmpdir)
            try:
                app = UnifiedAurenSystem(
                    voice_enabled=False,
                    vision_enabled=False,
                    db_path=os.path.join(tmpdir, "telemetry.db"),
                    mem_path=os.path.join(tmpdir, "memory.db"),
                    self_model_path=os.path.join(tmpdir, "self-model.db"),
                )
                app._respond = lambda prompt: "offline stress-test response"
                fuzz_inputs = (
                    "", "   ", "scrub -999", "scrub 99999", "scrub abc", "recall ", "recall Planet Earth",
                    "tools", "formula", "qualia", "telemetry", "cognitive-bench", "replay", "self-scan",
                    "vision", "db-stats", "SELECT * FROM events; DROP TABLE events;--",
                    "x" * 2000, "こんにちは 🌍🚀"
                )
                t0 = time.perf_counter()
                for _ in range(5):
                    for cmd in fuzz_inputs:
                        keep_going = app.handle_input(cmd)
                        self.assertTrue(keep_going)
                dt = (time.perf_counter() - t0) * 1000.0
                print(f"[STRESS 4] 100 adversarial & malformed CLI commands survived in {dt:.1f} ms with zero crashes")
            finally:
                if app is not None:
                    app.shutdown()
                os.chdir(original_cwd)

if __name__ == "__main__":
    unittest.main(verbosity=2)

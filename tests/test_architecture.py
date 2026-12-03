import os, tempfile, unittest
from core.event_bus import EventBus
from core.memory_engine import SemanticMemoryEngine
from core.tool_registry import ToolRegistry
from auren_unified import UnifiedAurenSystem

class TestAurenArchitecture(unittest.TestCase):
    def test_event_bus_pubsub(self):
        bus = EventBus()
        seen = list()
        bus.subscribe("sensor.test", lambda e: seen.append(e.payload.get("val")))
        bus.publish("sensor.test", "unit_test", {"val": 42})
        self.assertEqual(len(seen), 1)
        self.assertEqual(seen.pop(), 42)

    def test_semantic_memory_recall(self):
        fd, path = tempfile.mkstemp(suffix=".db"); os.close(fd)
        try:
            mem = SemanticMemoryEngine(db_path=path)
            mem.store("Auren was initialized on Planet Earth with ethical weights.", kind="genesis")
            mem.store("PID motor controller balances bipedal equilibrium.", kind="motor")
            hits = mem.recall("ethical weights on Planet Earth", top_k=1)
            self.assertIn("Planet Earth", str(hits))
        finally:
            os.remove(path)

    def test_tool_registry_fault_isolation(self):
        reg = ToolRegistry()
        reg.register("broken", "Raises error", lambda: 1 / 0)
        res = reg.invoke("broken")
        self.assertFalse(res.get("ok"))

    def test_full_orchestrator_ci(self):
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
                self.assertTrue(app.tools.invoke("self_audit").get("ok"))
                self.assertTrue(app.tools.invoke("chronos_scrub", year=50).get("ok"))
            finally:
                if app is not None:
                    app.shutdown()
                os.chdir(original_cwd)

    def test_autonomous_tool_schemas_and_hud(self):
        import web_hud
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
                schemas = app.tools.openai_schemas()
                self.assertTrue(len(schemas) >= 5)
                self.assertTrue(hasattr(web_hud, "launch_hud_background"))
            finally:
                if app is not None:
                    app.shutdown()
                os.chdir(original_cwd)


    def test_v4_3_cognitive_and_dsp_engines(self):
        from core.volume1_dsp_control import MerkleStateMachine, KalmanPIDController, ObjectPermanenceTracker
        from core.volume2_cognition import CausalDoCalculusEngine, LexicographicEthicsArbiter
        from core.volume3_metacognition import GlobalWorkspaceBroadcast
        fsm = MerkleStateMachine(); fsm.transition("CALIBRATING"); fsm.transition("ACTIVE")
        self.assertEqual(fsm.state, "ACTIVE")
        pid = KalmanPIDController(); self.assertTrue(pid.step(1.0, 0.0) > 0.0)
        trk = ObjectPermanenceTracker(); trk.update(((10.0, 10.0, 50.0, 50.0),)); out = trk.update(())
        self.assertEqual(next(iter(out.values())).get("status"), "OBJECT_PERMANENCE_ACTIVE")
        self.assertEqual(CausalDoCalculusEngine.backdoor_do({(1,0):0.8,(1,1):0.4}, {0:0.5,1:0.5}, 1), 0.6)
        self.assertFalse(LexicographicEthicsArbiter().evaluate(False, dict(truthfulness=1.0)).get("permitted"))
        win = GlobalWorkspaceBroadcast().compete((dict(module="ethics", safety_override=True), dict(module="audio", novelty=1.0)))
        self.assertEqual(win.get("module"), "ethics")

    def test_object_tracker_matches_each_existing_track_once_per_frame(self):
        from core.volume1_dsp_control import ObjectPermanenceTracker

        tracker = ObjectPermanenceTracker()
        tracker.update(((0.0, 0.0, 10.0, 10.0),))

        tracks = tracker.update((
            (0.0, 0.0, 10.0, 10.0),
            (2.0, 0.0, 10.0, 10.0),
        ))

        self.assertEqual(len(tracks), 2)
        self.assertEqual({track["status"] for track in tracks.values()}, {"VISIBLE"})


    def test_v5_frontier_engines(self):
        from core.neural_rag import HybridGraphRAGEngine
        from core.discovery_engine import AutonomousDiscoveryEngine
        from core.evolution_sandbox import EvolutionaryTuningSandbox
        from core.silicon_accel import AppleSiliconProfiler
        rag = HybridGraphRAGEngine()
        rag.ingest_fact("Auren", "created_by", "KrypticKode007")
        out = rag.multi_hop_query("KrypticKode007")
        self.assertTrue(len(out.get("reasoning_paths")) >= 1)

if __name__ == "__main__":
    unittest.main()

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
        app = UnifiedAurenSystem(voice_enabled=False, vision_enabled=False)
        self.assertTrue(app.tools.invoke("self_audit").get("ok"))
        self.assertTrue(app.tools.invoke("chronos_scrub", year=50).get("ok"))


    def test_autonomous_tool_schemas_and_hud(self):
        import web_hud
        app = UnifiedAurenSystem(voice_enabled=False, vision_enabled=False)
        schemas = app.tools.openai_schemas()
        self.assertTrue(len(schemas) >= 5)
        self.assertTrue(hasattr(web_hud, "launch_hud_background"))

if __name__ == "__main__":
    unittest.main()

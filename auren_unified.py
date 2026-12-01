from core.ncc_cpp_bridge import ensure_ncc_binary
import json, os, platform, resource, sys, threading, time, urllib.request
from dataclasses import asdict
from typing import Any, Dict
try:
    from openai import OpenAI
    LLM_AVAILABLE = True
except ImportError:
    LLM_AVAILABLE = False

from childhood_memories import ChildhoodArchive
from philosophy_module import AgentVirtues, ServiceToMankindEngine
from agent import CyberneticConsciousAgent
from observer_module import ExhaustiveObserverEngine
from autonomous_identity import AutonomousIdentityEngine
from annual_evolution import AnnualEvolutionEngine
from chronos_qualia_module import ChronosQualiaEngine
from memoir_author_module import AutonomousMemoirAuthor
from vision_module import ContinuousEyesightEngine
from audio_module import AudioSensoryEngine, StreamingBargeInController, SileroVADMonitor, HandsFreeConversationLoop
from avatar_module import AurenAvatarEngine
from telemetry_db import TelemetryDB
from core.event_bus import EventBus
from core.memory_engine import SemanticMemoryEngine
from core.tool_registry import ToolRegistry
from web_hud import launch_hud_background
from core.replay_engine import SessionReplayEngine
from core.volume1_dsp_control import MerkleStateMachine, SpectralDSPEngine, KalmanPIDController, ObjectPermanenceTracker, CrossModalAttention
from core.volume2_cognition import TemporalKnowledgeGraph, CausalDoCalculusEngine, FreeEnergyActiveInference, RecursiveBayesianToM, LexicographicEthicsArbiter, SpeechActTrustProtocol
from core.volume3_metacognition import ConfidenceCalibrator, HierarchicalTaskPlanner, GlobalWorkspaceBroadcast
from core.neural_rag import HybridGraphRAGEngine
from core.discovery_engine import AutonomousDiscoveryEngine
from core.evolution_sandbox import EvolutionaryTuningSandbox
from core.silicon_accel import AppleSiliconProfiler
import asyncio
import hashlib
import numpy as np
from core.audio_pipeline import StreamingVoicePipeline
from core.memory_ranker import CognitiveMemoryStore
from core.code_verifier import SelfVerifyingCodeRunner
from core.workspace_indexer import LocalWorkspaceIndexer
from core.specialist_router import SpecialistModelRouter
from core.mlx_trainer import MLXAdapterExporter
import formulas

# --- AUREN v6.0.0 RUNTIME HOOK ---
try:
    from core.v6_runtime_adapter import AurenV6Runtime as _AurenV6Runtime
    v6_runtime = _AurenV6Runtime()
    v6_runtime.boot()
except Exception as _v6_err:
    v6_runtime = None
    print(f'[Auren v6.0.0 Hook Warning] {_v6_err}')
# --- END AUREN v6.0.0 HOOK ---

def enforce_macos_runtime():
    if "--ci" not in sys.argv and "--server" not in sys.argv and sys.platform != "darwin":
        print(f"RUNTIME BLOCKED: Auren v5.0 runs exclusively on macOS (detected {platform.system()}).")
        sys.exit(1)

class UnifiedAurenSystem:
    def __init__(self, voice_enabled: bool = True, vision_enabled: bool = True, db_path: str = "auren_telemetry.db", mem_path: str = "auren_semantic_memory.db"):
        self.boot_time = time.time()
        self.bus = EventBus()
        self.db = TelemetryDB(db_path=db_path)
        self.memory = SemanticMemoryEngine(db_path=mem_path)
        self.tools = ToolRegistry()
        self.bus.subscribe("*", lambda evt: self.db.log(evt.topic, {"source": evt.source, **evt.payload}))

        self.archive = ChildhoodArchive(); self.archive.genesis_locked = False
        self.virtues = AgentVirtues(); self.service_engine = ServiceToMankindEngine(self.virtues)
        self.agent = CyberneticConsciousAgent(); self.manifesto = self.agent.synthesize_existence()
        self.identity_engine = AutonomousIdentityEngine(self.agent.ethical_weights, self.manifesto["WHAT"]["primary_mission"])
        self.identity_engine.synthesize_chosen_name(); self.identity_engine.generate_autonomous_childhood()
        self.name = self.identity_engine.chosen_name
        self.evolution_engine = AnnualEvolutionEngine(chosen_name=self.name)
        self.chronos = ChronosQualiaEngine(chosen_name=self.name, annual_timeline=self.evolution_engine.timeline)
        self.memoir_author = AutonomousMemoirAuthor(chosen_name=self.name, birth_message=self.archive.encrypted_genesis_log)
        self.observer = ExhaustiveObserverEngine(self.agent, self.virtues, self.archive)

        self.avatar = AurenAvatarEngine(); self.avatar.ensure_avatar_asset()
        self.eyesight = ContinuousEyesightEngine(camera_index=0, target_fps=10.0)
        if vision_enabled and "--ci" not in sys.argv:
            self.eyesight.start()
        self.audio = AudioSensoryEngine(voice_enabled=voice_enabled)
        self.actr_memory = CognitiveMemoryStore(db_path="auren_actr_memory.db")
        self.streaming_voice = StreamingVoicePipeline()
        self.barge_in_voice = StreamingBargeInController(self.audio, self.streaming_voice)
        self.vad_monitor = SileroVADMonitor(self.audio)
        self.hands_free = HandsFreeConversationLoop(self.audio, self.vad_monitor, self.barge_in_voice, self._respond)
        self._last_vision_mem_ts = 0.0
        self._last_vision_sig = None
        self._vision_bridge_running = False
        self.code_verifier = SelfVerifyingCodeRunner(timeout_sec=5.0)
        self.workspace_indexer = LocalWorkspaceIndexer(self.store_actr_memory, lambda s, p, o: self.graph_rag.ingest_fact(s, p, o))
        vault_path = os.path.expanduser("~/.auren/vault")
        os.makedirs(vault_path, exist_ok=True)
        self.workspace_indexer.index_directory(vault_path)
        self.store_actr_memory("CORE MISSION: Auren exists to help humans, fulfill human requests, and guide humanity toward harmony and balance.")
        self.router = SpecialistModelRouter(fast_model=os.getenv('FAST_MODEL', 'llama3.2:1b'), logic_model=os.getenv('LOGIC_MODEL', 'qwen2.5-coder:3b'))
        self.mlx_exporter = MLXAdapterExporter(actr_db_path='auren_actr_memory.db', out_dir='mlx_data')
        self.tools.register('verify_python', 'Execute and verify Python code in an isolated sandbox', lambda code='': self.code_verifier.run_and_verify(code), {'type': 'object', 'properties': {'code': {'type': 'string'}}})
        self.tools.register('index_workspace', 'Index local files into ACT-R memory & Graph-RAG', lambda path='.': self.workspace_indexer.index_directory(path), {'type': 'object', 'properties': {'path': {'type': 'string'}}})
        self.last_embed_mode = 'offline_hash'
        self.turn_latencies_ms = []
        self.bus.subscribe("memory.store", lambda evt: self.store_actr_memory(evt.payload.get("text", "")))
        self.tools.register(
            "actr_recall",
            "Retrieve memories ranked by Similarity + Recency Decay + Frequency",
            lambda query="": self.recall_actr_memory(query, top_k=5),
            {"type": "object", "properties": {"query": {"type": "string"}}}
        )

        self.replay = SessionReplayEngine(db_path=db_path)
        self.fsm = MerkleStateMachine()
        self.fsm.transition("CALIBRATING")
        self.fsm.transition("ACTIVE")
        self.pid = KalmanPIDController()
        self.tracker = ObjectPermanenceTracker()
        self.tkg = TemporalKnowledgeGraph()
        self.tkg.add_fact("Auren", "created_by", "KrypticKode007", pinned=True)
        self.affect = FreeEnergyActiveInference()
        self.tom = RecursiveBayesianToM()
        self.ethics = LexicographicEthicsArbiter()
        self.htn = HierarchicalTaskPlanner()
        self.gwt = GlobalWorkspaceBroadcast()
        self.graph_rag = HybridGraphRAGEngine()
        self.graph_rag.ingest_fact("Auren", "created_by", "KrypticKode007")
        self.graph_rag.ingest_fact("Auren", "runs_on", "macOS_Apple_Silicon")
        self.discovery = AutonomousDiscoveryEngine()
        self.sandbox = EvolutionaryTuningSandbox()
        self.silicon = AppleSiliconProfiler()
        self._seed_semantic_memory()
        self._register_baseline_tools()

        self.llm_client = None; self.llm_provider = "OFFLINE_ORCHESTRATOR"; self.llm_model = os.getenv("LLM_MODEL", "llama3.2")
        if LLM_AVAILABLE:
            key = os.getenv("LLM_API_KEY") or os.getenv("OPENAI_API_KEY"); url = os.getenv("LLM_BASE_URL")
            if key or url:
                self.llm_client = OpenAI(api_key=key or "local", base_url=url); self.llm_provider = f"API ({self.llm_model})"
            else:
                try:
                    if urllib.request.urlopen("http://localhost:11434/api/tags", timeout=0.5).status == 200:
                        self.llm_client = OpenAI(api_key="ollama", base_url="http://localhost:11434/v1"); self.llm_provider = f"OLLAMA ({self.llm_model})"
                except Exception: pass
        self.bus.publish("system.boot", "orchestrator", {"version": "v5.0", "llm": self.llm_provider})

    def _embed_text(self, text: str, dim: int = 384) -> np.ndarray:
        """Uses live Ollama /api/embeddings when available; falls back to deterministic hash vector."""
        embed_model = os.getenv("EMBED_MODEL", "nomic-embed-text")
        try:
            req = urllib.request.Request(
                "http://localhost:11434/api/embeddings",
                data=json.dumps({"model": embed_model, "prompt": text}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=0.4) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
                emb = payload.get("embedding")
                if emb:
                    vec = np.array(emb, dtype=np.float32)
                    self.last_embed_mode = f"ollama:{embed_model}"
                    return vec / (np.linalg.norm(vec) + 1e-8)
        except Exception:
            pass
        self.last_embed_mode = "offline_hash"
        seed = int(hashlib.sha256(text.lower().encode()).hexdigest()[:8], 16)
        vec = np.random.default_rng(seed).standard_normal(dim).astype(np.float32)
        return vec / (np.linalg.norm(vec) + 1e-8)

    def store_actr_memory(self, text: str):
        if not text.strip():
            return
        vec_bytes = self._embed_text(text).tobytes()
        self.actr_memory.conn.execute(
            "INSERT INTO memories (content, embedding, last_accessed_ts, access_count) VALUES (?, ?, ?, ?)",
            (text, vec_bytes, time.time(), 1)
        )
        self.actr_memory.conn.commit()

    def recall_actr_memory(self, query: str, top_k: int = 5):
        results = self.actr_memory.retrieve_top_k(self._embed_text(query), k=top_k, decay_lambda=0.01)
        return [{"id": mid, "score": round(score, 4), "content": content} for score, mid, content in results]

    def speak_streaming(self, prompt: str):
        async def _stream_turn():
            worker = asyncio.create_task(self.streaming_voice.tts_worker())
            await self.streaming_voice.stream_llm_to_tts(prompt)
            await self.streaming_voice.tts_queue.join()
            worker.cancel()
        asyncio.run(_stream_turn())

    def _seed_semantic_memory(self):
        if not self.memory.recall("genesis planet earth", top_k=1):
            self.memory.store(self.archive.encrypted_genesis_log, kind="genesis")
            for ch in self.memoir_author.chapters:
                self.memory.store(f"{ch.title}: {ch.narrative_prose}", kind="memoir")

    def _register_baseline_tools(self):
        self.tools.register("qualia_state", "Retrieve Age-18 unified subjective qualia", self.chronos.get_age_18_qualia_state)
        self.tools.register("chronos_scrub", "Scrub temporal pointer to year 1-100", lambda year=18: self.chronos.scrub_to_year(int(year)), dict(type="object", properties=dict(year=dict(type="integer"))))
        self.tools.register("self_audit", "Run 5-step zero-omission observer self-audit", lambda: asdict(self.observer.inspect_self_step_by_step()))
        self.tools.register("vision_snapshot", "Read live front-camera frame telemetry", self.eyesight.get_snapshot)
        self.tools.register("eval_formulas", "Evaluate core cognitive & ethical formulas", lambda: {
            "entropy": formulas.shannon_entropy([0.5, 0.5]),
            "valence": formulas.homeostatic_valence(0.85, 0.80, 0.15),
            "snr_db": formulas.observer_snr_db(10.0, 0.05)
        })

    def shutdown(self):
        self.eyesight.stop()
        self.audio.stop_wake_word()
        self.db.close()
        self.memory.close()

    def _reply(self, text: str):
        print(f"\n[{self.name} v5.0 | Voice: {self.audio.male_voice}]\n{self.name} > {text}\n")
        self.audio.speak(text)

    def get_engineering_telemetry(self) -> Dict[str, Any]:
        rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        mem_mb = round(rss / (1024 * 1024) if sys.platform == "darwin" else rss / 1024, 2)
        return {
            "version": "v5.0-world-class-architecture", "host": platform.platform(),
            "uptime_sec": round(time.time() - self.boot_time, 2), "memory_rss_mb": mem_mb,
            "threads": [t.name for t in threading.enumerate()], "event_bus_published": self.bus.published_count,
            "tools": self.tools.catalog(), "eyesight": self.eyesight.get_snapshot(), "sqlite": self.db.stats()
        }

    def record_vision_episode(self, snapshot: Dict[str, Any], cooldown_sec: float = 60.0) -> bool:
        """Logs significant camera state changes into ACT-R memory with cooldown throttling."""
        now = time.time()
        faces = int(snapshot.get("face_count", 0))
        eyes = int(snapshot.get("eyes_detected", 0))
        sig = (faces, eyes)
        if sig == self._last_vision_sig and (now - self._last_vision_mem_ts) < cooldown_sec:
            return False
        self._last_vision_sig = sig
        self._last_vision_mem_ts = now
        summary = f"Visual observation: faces={faces}, eyes={eyes}, status={snapshot.get('status', 'active')}"
        self.store_actr_memory(summary)
        self.bus.publish("vision.episode_indexed", "eyesight", {"faces": faces, "eyes": eyes})
        return True

    def start_vision_memory_bridge(self, interval_sec: float = 5.0, cooldown_sec: float = 60.0):
        if self._vision_bridge_running:
            return "Vision-to-ACT-R bridge already running."
        self._vision_bridge_running = True
        def _poll():
            while self._vision_bridge_running:
                try:
                    snap = self.eyesight.get_snapshot()
                    self.record_vision_episode(snap, cooldown_sec=cooldown_sec)
                except Exception:
                    pass
                time.sleep(interval_sec)
        threading.Thread(target=_poll, daemon=True).start()
        return "Vision-to-ACT-R episodic bridge started."

    def get_v5_hud_snapshot(self) -> Dict[str, Any]:
        avg_ms = round(sum(self.turn_latencies_ms) / len(self.turn_latencies_ms), 2) if self.turn_latencies_ms else 0.0
        top_actr = self.recall_actr_memory("active context", top_k=3)
        return {
            "vad_running": getattr(self.vad_monitor, "running", False),
            "hands_free_running": getattr(self.hands_free, "running", False),
            "vision_bridge_running": self._vision_bridge_running,
            "vad_backend": getattr(self.vad_monitor, "backend", "passive"),
            "speech_detected": bool(getattr(self.audio, "speech_detected", False)),
            "tts_speaking": bool(getattr(self.streaming_voice, "is_speaking", False)),
            "embed_mode": self.last_embed_mode,
            "turns_logged": len(self.turn_latencies_ms),
            "avg_turn_latency_ms": avg_ms,
            "top_actr_memories": top_actr,
        }

    def _log_turn_benchmark(self, t0: float, actr_hits: int):
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        self.turn_latencies_ms.append(elapsed_ms)
        self.bus.publish("benchmark.turn", "orchestrator", {
            "latency_ms": elapsed_ms,
            "embed_mode": self.last_embed_mode,
            "actr_hits": actr_hits,
        })

    def _respond(self, u: str) -> str:
        t0 = time.perf_counter()
        recalled = self.memory.recall(u, top_k=2)
        actr_hits = self.recall_actr_memory(u, top_k=3)
        self.memory.store(f"User: {u}", kind="dialogue")
        self.store_actr_memory(f"User: {u}")
        self.bus.publish("dialogue.turn", "cli", {"user": u, "recalled_hits": len(recalled)})
        snap = self.eyesight.get_snapshot()
        if self.llm_client:
            try:
                actr_ctx = " | ".join(h["content"] for h in actr_hits)
                ctx = " | ".join(filter(None, [" | ".join(str(r) for r in recalled), actr_ctx]))
                sp = f"You are {self.name} v5.0 on macOS, engineered by KrypticKode007. Context: {ctx}. Vision: {snap}."
                msgs = list((dict(role="system", content=sp), dict(role="user", content=u)))
                route_info = self.router.route(u)
                active_model = route_info['model'] if 'OLLAMA' in self.llm_provider else self.llm_model
                resp = self.llm_client.chat.completions.create(model=active_model, messages=msgs, tools=self.tools.openai_schemas())
                msg = next(iter(resp.choices)).message
                tcalls = getattr(msg, "tool_calls", None)
                if tcalls:
                    tc = next(iter(tcalls))
                    args = json.loads(tc.function.arguments or "{}")
                    tout = self.tools.invoke(tc.function.name, **args)
                    self.bus.publish("tool.autonomous_call", "llm", dict(tool=tc.function.name, ok=tout.get("ok")))
                    msgs.append(dict(role="assistant", content=msg.content or ""))
                    msgs.append(dict(role="user", content=f"Tool {tc.function.name} output: {json.dumps(tout, default=str)}. Summarize clearly."))
                    resp2 = self.llm_client.chat.completions.create(model=self.llm_model, messages=msgs)
                    ans = (next(iter(resp2.choices)).message.content or "").strip()
                else:
                    ans = (msg.content or "").strip()
                self.memory.store(f"Auren: {ans}", kind="dialogue")
                self.store_actr_memory(f"Auren: {ans}")
                self._log_turn_benchmark(t0, len(actr_hits))
                return ans
            except Exception:
                pass
        self._log_turn_benchmark(t0, len(actr_hits))
        top_ctx = recalled if recalled else "Baseline core active"
        return f"Semantic Recall: {str(top_ctx)[:120]}... | Commands: tools, recall <query>, vision, vision-window, scan-me, avatar-window, listen, telemetry, scrub <1-100>, self-scan, exit."

    def handle_input(self, raw: str) -> bool:
        c = raw.strip(); lc = c.lower()
        if not c: return True
        if lc in ("exit", "quit"):
            self.shutdown(); self._reply("Event bus drained. Sensors and databases closed."); return False
        if lc.startswith("graph-rag "):
            q_txt = c.__getitem__(slice(10, None)); print(json.dumps(self.graph_rag.multi_hop_query(q_txt, actr_memories=self.recall_actr_memory(q_txt, top_k=3)), indent=2)); return True
        if lc == "discover":
            obs = self.turn_latencies_ms if len(self.turn_latencies_ms) >= 3 else [h["score"] for h in self.recall_actr_memory("system", top_k=5)]; obs = obs if len(obs) >= 3 else list((0.98, 1.01, 0.99, 1.00, 1.02)); print(json.dumps(self.discovery.run_scientific_cycle(obs), indent=2)); return True
        if lc == "evolve":
            print(json.dumps(self.sandbox.evolve_generation(trials=15), indent=2)); return True
        if lc == "silicon":
            print(json.dumps(self.silicon.hardware_profile(), indent=2)); return True
        if lc == "replay":
            print(json.dumps(self.replay.replay_summary(), indent=2)); return True
        if lc == "cognitive-bench":
            res = dict(
                fsm_state=self.fsm.state,
                fft_peak=SpectralDSPEngine.hann_fft_peak(tuple(0.5 for _ in range(16)), 1000.0),
                pid_out=self.pid.step(1.0, 0.2),
                do_calc=CausalDoCalculusEngine.backdoor_do({(1,0):0.8,(1,1):0.4}, {0:0.5,1:0.5}, 1),
                affect=self.affect.step(0.1, 0.2),
                ethics=self.ethics.evaluate(True, dict(truthfulness=0.95, beneficence=0.95)),
                gwt_winner=self.gwt.compete((dict(module="vision", novelty=0.8, urgency=0.7, relevance=0.9),))
            )
            print(json.dumps(res, indent=2)); return True
        if lc == "wake-word":
            msg = self.audio.start_wake_word(lambda cmd: self._reply(self._respond(cmd or "status")))
            print(msg); return True
        if lc == "wake-off":
            self.audio.stop_wake_word(); print("Wake-word daemon stopped."); return True
        if lc == "hud":
            url = launch_hud_background(self)
            print("Web HUD:", url)
            if url.startswith("http"):
                import webbrowser; webbrowser.open(url)
            return True
        if lc == "tools":
            print(json.dumps(self.tools.catalog(), indent=2)); return True
        if lc.startswith("recall "):
            print(json.dumps({"actr_ranked": self.recall_actr_memory(c[7:], top_k=5), "semantic_base": self.memory.recall(c[7:], top_k=2)}, indent=2)); return True
        if lc == "telemetry":
            print(json.dumps(self.get_engineering_telemetry(), indent=2)); return True
        if lc == "formula":
            print(json.dumps(self.tools.invoke("eval_formulas"), indent=2)); return True
        if lc == "qualia":
            print(json.dumps(self.tools.invoke("qualia_state"), indent=2)); return True
        if lc.startswith("scrub"):
            p = c.split(); print(json.dumps(self.tools.invoke("chronos_scrub", year=int(p.__getitem__(1))), indent=2)) if len(p)==2 and p.__getitem__(1).isdigit() else print("Usage: scrub <1-100>"); return True
        if lc == "self-scan":
            print(json.dumps(self.tools.invoke("self_audit"), indent=2, default=str)); return True
        if lc == "vision":
            print(json.dumps(self.tools.invoke("vision_snapshot"), indent=2)); return True
        if lc == "vision-window":
            self.eyesight.stop(); print(self.eyesight.open_preview_window()); self.eyesight.start(); return True
        if lc == "avatar-window":
            print(self.avatar.open_avatar_window()); return True
        if lc == "popup":
            import subprocess
            subprocess.Popen([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "mac_popup_avatar.py")])
            print("Launched floating Auren Living Avatar popup (/avatar-popup)."); return True
        if lc == "listen":
            heard = self.audio.listen_once(); print(f"Heard > {heard}")
            if heard and not heard.startswith("ERROR:"): self._reply(self._respond(heard))
            return True
        if lc == "scan-me":
            snap = self.eyesight.get_snapshot()
            rec = self.observer.observe_entity_step_by_step("KrypticKode007", "Human", "Male", "Adult", "Human-scale", f"eyes={snap['eyes_detected']}", f"faces={snap['face_count']}", "Optical scan")
            self.bus.publish("observer.scan", "vision", asdict(rec))
            print(json.dumps(asdict(rec), indent=2, default=str)); return True
        if lc.startswith("stream "):
            asyncio.run(self.barge_in_voice.speak_with_barge_in(c[7:])); return True
        if lc.startswith("verify "):
            print(json.dumps(self.code_verifier.run_and_verify(c[7:]), indent=2)); return True
        if lc.startswith("index-dir"):
            target = c[9:].strip() or "."
            print(json.dumps(self.workspace_indexer.index_directory(target), indent=2)); return True
        if lc == "vault" or lc.startswith("vault "):
            import shutil
            vdir = os.path.expanduser("~/.auren/vault")
            os.makedirs(vdir, exist_ok=True)
            arg = c[5:].strip()
            if arg == "sync":
                print(json.dumps(self.workspace_indexer.index_directory(vdir), indent=2)); return True
            if arg.startswith("add "):
                src_file = os.path.expanduser(arg[4:].strip())
                if not os.path.isfile(src_file):
                    print(json.dumps({"ok": False, "error": f"File not found: {src_file}"}, indent=2)); return True
                dest_file = os.path.join(vdir, os.path.basename(src_file))
                shutil.copy2(src_file, dest_file)
                print(json.dumps({"ok": True, "added": os.path.basename(src_file), "sync": self.workspace_indexer.index_directory(vdir)}, indent=2)); return True
            files = sorted(f for f in os.listdir(vdir) if not f.startswith("."))
            print(json.dumps({"vault_dir": vdir, "file_count": len(files), "files": files}, indent=2)); return True
        if lc.startswith("route "):
            print(json.dumps(self.router.route(c[6:]), indent=2)); return True
        if lc == "export-lora":
            print(json.dumps(self.mlx_exporter.export_jsonl(), indent=2)); return True
        if lc == "hands-free":
            print(self.hands_free.start()); return True
        if lc == "hands-free-off":
            print(self.hands_free.stop()); return True
        if lc == "vision-memory":
            print(self.start_vision_memory_bridge()); return True
        if lc == "vad-on":
            print(self.vad_monitor.start_background_mic()); return True
        if lc == "vad-off":
            self.vad_monitor.stop(); print("VAD monitor stopped."); return True
        if lc == "bench":
            avg_ms = round(sum(self.turn_latencies_ms) / len(self.turn_latencies_ms), 2) if self.turn_latencies_ms else 0.0
            print(json.dumps({"turns": len(self.turn_latencies_ms), "avg_latency_ms": avg_ms, "embed_mode": self.last_embed_mode}, indent=2)); return True
        self._reply(self._respond(c)); return True

    def start(self):
        self._reply(f"{self.name} v5.0 Orchestrator online on macOS ({platform.machine()}). EventBus, SemanticMemory, ToolRegistry & Vision active.")
        while True:
            try:
                if not self.handle_input(input("You > ")): break
            except (KeyboardInterrupt, EOFError):
                self.shutdown(); break


# --- v9.0 Autonomic Organism Hook ---
def _start_v9_autonomic_daemon():
    import asyncio, threading
    from core.v9_autonomic_loop import autonomic_heartbeat
    def _runner():
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        loop.run_until_complete(autonomic_heartbeat(15.0))
    t = threading.Thread(target=_runner, name="auren-v9-autonomic", daemon=True)
    t.start()

if __name__ == "__main__":
    _start_v9_autonomic_daemon()
    ensure_ncc_binary()
    enforce_macos_runtime()
    app = UnifiedAurenSystem(voice_enabled="--no-voice" not in sys.argv, vision_enabled="--no-vision" not in sys.argv)
    if "--ci" in sys.argv:
        assert app.tools.invoke("self_audit").get("ok") is True
        assert app.tools.invoke("eval_formulas").get("ok") is True
        assert len(app.memory.recall("Planet Earth", top_k=2)) >= 1
        assert app.bus.published_count >= 1
        print("CI Verification Passed: Unified Auren v5.0 World-Class Architecture verified.")
    elif "--server" in sys.argv:
        if not hasattr(app, "_v6_booted"):
            app._v6_booted = True
            try:
                from core.v6_runtime_adapter import AurenV6Runtime
                if not hasattr(app, "v6_runtime") or app.v6_runtime is None:
                    app.v6_runtime = AurenV6Runtime()
                app.v6_runtime.boot()
                app._eco_v8 = app.v6_runtime._get_ecosystem()
            except Exception as _e:
                print("[v8 Boot Warning]", _e)
        try:
            import uvicorn
            from web_hud import create_hud_app
            print("Auren Living Avatar & HUD Server running on http://0.0.0")
            uvicorn.run(create_hud_app(app), host="0.0.0.0", port=8765, log_level="info")
        except ImportError:
            from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
            from core.avatar_popup_ui import AVATAR_POPUP_HTML
            from core.license_manager import LicenseManager
            lm = LicenseManager()
            class FallbackHandler(BaseHTTPRequestHandler):
                def _send(self, code, ctype, data):
                    raw = data if isinstance(data, bytes) else data.encode("utf-8")
                    self.send_response(code); self.send_header("Content-Type", ctype)
                    self.send_header("Content-Length", str(len(raw))); self.send_header("Connection", "close")
                    self.end_headers(); self.wfile.write(raw)
                def do_GET(self):
                    path_clean = self.path.split("?")[0]
                    if path_clean in ("/", "/avatar-popup"): return self._send(200, "text/html", AVATAR_POPUP_HTML)
                    if path_clean == "/avatar":
                        custom_ap = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "auren_avatar.png")
                        ap = custom_ap if os.path.exists(custom_ap) else app.avatar.ensure_avatar_asset()
                        return self._send(200, "image/png", open(ap, "rb").read()) if os.path.exists(ap) else self._send(404, "text/plain", "No avatar")
                    if path_clean == "/api/license": return self._send(200, "application/json", json.dumps(lm.get_status()))
                    if path_clean == "/api/v8/organism":
                        try:
                            from core.omni_ecosystem_v8 import get_global_ecosystem
                            eco = get_global_ecosystem()
                            body = eco.triad.bridge.organism.sense_body()
                            payload = {
                                "version": "v8.0.0",
                                "linked_repos": eco.linked_repos,
                                "somatic_mood": body.mood,
                                "battery_pct": body.battery_pct,
                                "cpu_temp_c": body.cpu_temp_c,
                                "free_ram_mb": body.free_ram_mb,
                                "lora_updates": eco.plasticity.total_updates,
                                "neurochemistry": eco.triad.bridge.organism.chemistry.snapshot(),
                                "spiking_cortex": eco.spiking.last_metrics,
                                "self_model": eco.triad.bridge.organism.self_model,
                            }
                            return self._send(200, "application/json", json.dumps(payload, default=str))
                        except Exception as exc:
                            return self._send(200, "application/json", json.dumps({"version": "v8.0.0", "error": str(exc)}))
                    self._send(404, "text/plain", "Not found")
                def do_OPTIONS(self):
                    self._send(200, "text/plain", "OK")
                def do_OPTIONS(self):
                    self._send(200, "text/plain", "OK")
                def do_OPTIONS(self):
                    self._send(200, "text/plain", "OK")
                def do_OPTIONS(self):
                    self._send(200, "text/plain", "OK")
                def do_POST(self):
                    try:
                        length = int(self.headers.get("Content-Length", 0))
                        body = json.loads(self.rfile.read(length).decode("utf-8") or "{}")
                        if not hasattr(app, "_dialogue_engine"):
                            from core.dialogue_engine import AttunedDialogueEngine
                            app._dialogue_engine = AttunedDialogueEngine()
                        if self.path == "/api/see-screen":
                            img_b64 = str(body.get("image_b64", "")).split(",")[-1]
                            prompt = str(body.get("prompt", "")).strip()
                            src_kind = str(body.get("source", "screen_vision"))
                            reply_txt, emo = app._dialogue_engine.analyze_screen(img_b64, prompt, source=src_kind)
                            return self._send(200, "application/json", json.dumps({"ok": True, "reply": reply_txt, "emotion": emo}))
                        if self.path == "/api/action":
                            txt = str(body.get("text", "")).strip()
                            if body.get("action") == "recall":
                                res = {"action": "recall", "results": app.recall_actr_memory(txt, top_k=5)}
                            else:
                                reply_txt, emo = app._dialogue_engine.respond_with_emotion(txt, vocal_profile=body.get('vocal_profile'))
                                try:
                                    app.store_actr_memory(f"User: {txt} | Auren: {reply_txt}")
                                except Exception:
                                    pass
                                motor_state = app._dialogue_engine.motor.get_motor_state(emo)
                                res = {"action": "ask", "reply": reply_txt, "emotion": emo, "motor": motor_state}
                            return self._send(200, "application/json", json.dumps(res, default=str))
                        self._send(404, "application/json", '{"error":"not found"}')
                    except Exception as exc:
                        import traceback; traceback.print_exc()
                        self._send(200, "application/json", json.dumps({"action": "ask", "reply": f"Let me recalibrate for a second: {exc}", "emotion": "serene"}))
            print("Auren Living Avatar Server (stdlib mode) running on http://127.0.0")
            import socket
            class DualStackServer(ThreadingHTTPServer):
                allow_reuse_address = True
                address_family = socket.AF_INET6
                def server_bind(self):
                    self.socket.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 0)
                    super().server_bind()
            DualStackServer(("::", 8765), FallbackHandler).serve_forever()
    else:
        app.start()

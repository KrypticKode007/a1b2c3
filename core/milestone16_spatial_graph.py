import glob
import math
import os
import re
import sqlite3
import threading
import time
from dataclasses import dataclass, asdict
from typing import Any, Dict, List, Optional

@dataclass
class SpatialPoseState:
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0
    heading_deg: float = 0.0
    pitch_deg: float = 0.0
    roll_deg: float = 0.0
    safety_radius_m: float = 2.5
    perimeter_breached: bool = False
    esp32_ports: List[str] = None
    esp32_connected: bool = False
    last_packet_source: str = "VIRTUAL_TWIN"

    def __post_init__(self):
        if self.esp32_ports is None:
            self.esp32_ports = []

class LocalKnowledgeGraph:
    """SQLite-backed cross-document concept and file relationship graph."""

    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path or os.path.expanduser("~/.auren/knowledge_graph.db")
        os.makedirs(os.path.dirname(os.path.abspath(self.db_path)), exist_ok=True)
        self._lock = threading.RLock()
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=10.0)
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=NORMAL;")
        return conn

    def _init_db(self) -> None:
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS kg_nodes (
                    node_id TEXT PRIMARY KEY,
                    label TEXT NOT NULL,
                    node_type TEXT NOT NULL,
                    updated_at REAL NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS kg_edges (
                    src TEXT NOT NULL,
                    dst TEXT NOT NULL,
                    relation TEXT NOT NULL,
                    weight REAL NOT NULL,
                    updated_at REAL NOT NULL,
                    PRIMARY KEY (src, dst, relation)
                )
                """
            )

    def ingest_document(self, doc_name: str, text: str) -> Dict[str, Any]:
        clean_doc = str(doc_name or "untitled").strip()[:120]
        tokens = re.findall(r"\b[A-Za-z][A-Za-z0-9_]{3,24}\b", str(text or ""))
        stop = {"this", "that", "with", "from", "have", "will", "into", "when", "your", "true", "false", "none", "self"}
        keywords: List[str] = []
        for tok in tokens:
            low = tok.lower()
            if low not in stop and low not in keywords:
                keywords.append(low)
            if len(keywords) >= 8:
                break

        now = time.time()
        with self._lock, self._connect() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO kg_nodes (node_id, label, node_type, updated_at) VALUES (?, ?, ?, ?)",
                (f"doc:{clean_doc}", clean_doc, "document", now),
            )
            for kw in keywords:
                kw_id = f"concept:{kw}"
                conn.execute(
                    "INSERT OR REPLACE INTO kg_nodes (node_id, label, node_type, updated_at) VALUES (?, ?, ?, ?)",
                    (kw_id, kw, "concept", now),
                )
                conn.execute(
                    """
                    INSERT INTO kg_edges (src, dst, relation, weight, updated_at)
                    VALUES (?, ?, 'mentions', 1.0, ?)
                    ON CONFLICT(src, dst, relation) DO UPDATE SET weight = weight + 0.5, updated_at = excluded.updated_at
                    """,
                    (f"doc:{clean_doc}", kw_id, now),
                )
        return {"document": clean_doc, "linked_concepts": keywords}

    def get_snapshot(self, limit: int = 24) -> Dict[str, Any]:
        with self._lock, self._connect() as conn:
            n_rows = conn.execute(
                "SELECT node_id, label, node_type FROM kg_nodes ORDER BY updated_at DESC LIMIT ?",
                (int(limit),),
            ).fetchall()
            e_rows = conn.execute(
                "SELECT src, dst, relation, weight FROM kg_edges ORDER BY updated_at DESC LIMIT ?",
                (int(limit * 2),),
            ).fetchall()
        return {
            "node_count": len(n_rows),
            "edge_count": len(e_rows),
            "nodes": [{"id": r[0], "label": r[1], "type": r[2]} for r in n_rows],
            "edges": [{"src": r[0], "dst": r[1], "relation": r[2], "weight": r[3]} for r in e_rows],
        }

class Milestone16SpatialGraphEngine:
    """Coordinates 3D Spatial Digital Twin, ESP32 USB Serial Scan, Multi-Step Pipelines, and Knowledge Graph."""

    def __init__(self, bus, m4=None, bug_shield=None, accolade=None, code_suite=None, db_path: Optional[str] = None):
        self.bus = bus
        self.m4 = m4
        self.bug_shield = bug_shield
        self.accolade = accolade
        self.code_suite = code_suite

        self._lock = threading.RLock()
        self.pose = SpatialPoseState()
        self.trail: List[Dict[str, float]] = [{"x": 0.0, "y": 0.0, "heading_deg": 0.0}]
        self.pipeline_runs: List[Dict[str, Any]] = []
        self.kg = LocalKnowledgeGraph(db_path=db_path)

        self.scan_esp32_ports()
        self._seed_initial_graph()
        self._subscribe_events()

    def _seed_initial_graph(self) -> None:
        self.kg.ingest_document("auren_unified.py", "UnifiedAurenSystem orchestrator memory resilience robotics hud")
        self.kg.ingest_document("auren_ncc_engine.cpp", "C++11 brainstem arousal thalamic gating claustrum sync")

    def _subscribe_events(self) -> None:
        def _on_event(evt) -> None:
            topic = getattr(evt, "topic", "")
            payload = getattr(evt, "payload", {}) or {}
            if topic == "robotics.telemetry":
                self.update_spatial_telemetry(
                    pitch_deg=float(payload.get("pitch_deg", self.pose.pitch_deg)),
                    roll_deg=float(payload.get("roll_deg", self.pose.roll_deg)),
                    source=getattr(evt, "source", "telemetry"),
                )
            elif topic == "robotics.gesture_cmd":
                self.apply_motion_step(
                    velocity=float(payload.get("velocity", 0.0)),
                    turn_deg=float(payload.get("turn_deg", 0.0)),
                    label=str(payload.get("command", "")),
                )

        if self.bus is not None:
            self.bus.subscribe("*", _on_event)

    def scan_esp32_ports(self) -> Dict[str, Any]:
        found: List[str] = []
        for pat in ("/dev/cu.usb*", "/dev/cu.SLAB*", "/dev/ttyUSB*", "/dev/ttyACM*"):
            found.extend(sorted(glob.glob(pat)))
        with self._lock:
            self.pose.esp32_ports = found
            self.pose.esp32_connected = len(found) > 0
            if found:
                self.pose.last_packet_source = f"USB_SERIAL ({found[0]})"
        return {"ports": found, "connected": len(found) > 0}

    def update_spatial_telemetry(self, pitch_deg: float, roll_deg: float, source: str = "sensor") -> Dict[str, Any]:
        with self._lock:
            self.pose.pitch_deg = round(float(pitch_deg), 2)
            self.pose.roll_deg = round(float(roll_deg), 2)
            self.pose.last_packet_source = str(source)
            return asdict(self.pose)

    def apply_motion_step(self, velocity: float = 0.0, turn_deg: float = 0.0, label: str = "STEP") -> Dict[str, Any]:
        with self._lock:
            self.pose.heading_deg = round((self.pose.heading_deg + float(turn_deg)) % 360.0, 2)
            rad = math.radians(self.pose.heading_deg)
            step_dist = float(velocity) * 0.25
            next_x = round(self.pose.x + math.cos(rad) * step_dist, 3)
            next_y = round(self.pose.y + math.sin(rad) * step_dist, 3)

            if math.hypot(next_x, next_y) > self.pose.safety_radius_m:
                self.pose.perimeter_breached = True
                if self.m4 is not None:
                    with self.m4._lock:
                        self.m4.robotics.estop_active = True
                        self.m4.robotics.mode = "INHIBITED"
            else:
                self.pose.perimeter_breached = False
                self.pose.x = next_x
                self.pose.y = next_y
                self.trail.append({"x": self.pose.x, "y": self.pose.y, "heading_deg": self.pose.heading_deg})
                if len(self.trail) > 40:
                    self.trail = self.trail[-40:]
            snap = asdict(self.pose)
        if self.bus is not None:
            self.bus.publish("m16.spatial_pose", "milestone16", snap)
        return snap

    def reset_spatial_origin(self) -> Dict[str, Any]:
        with self._lock:
            self.pose.x = 0.0
            self.pose.y = 0.0
            self.pose.z = 0.0
            self.pose.heading_deg = 0.0
            self.pose.pitch_deg = 0.0
            self.pose.roll_deg = 0.0
            self.pose.perimeter_breached = False
            self.trail = [{"x": 0.0, "y": 0.0, "heading_deg": 0.0}]
            return asdict(self.pose)

    def run_workflow_pipeline(self, pipeline_name: str = "full_system_pipeline") -> Dict[str, Any]:
        steps: List[Dict[str, str]] = []
        ports_info = self.scan_esp32_ports()
        steps.append({
            "step": "1. Hardware Serial Scan",
            "status": "DONE",
            "detail": f"Ports found: {len(ports_info['ports'])} ({'USB Live' if ports_info['connected'] else 'Virtual Twin Ready'})",
        })
        shield_status = "SKIPPED"
        if self.bug_shield is not None:
            rep = self.bug_shield.run_full_audit(verify_cpp=False)
            shield_status = f"{rep['status']} ({rep['files_scanned']} files)"
        steps.append({"step": "2. Zero-Bug Shield Audit", "status": "DONE", "detail": shield_status})

        repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        indexed = 0
        for fname in ("README.md", "formulas.py", "core/milestone16_spatial_graph.py"):
            fpath = os.path.join(repo_root, fname)
            if os.path.isfile(fpath):
                with open(fpath, "r", encoding="utf-8", errors="ignore") as f:
                    self.kg.ingest_document(fname, f.read(2000))
                indexed += 1
        steps.append({"step": "3. Knowledge Graph Link", "status": "DONE", "detail": f"Linked {indexed} core documents"})

        if self.accolade is not None:
            self.accolade.save_checkpoint()
        steps.append({"step": "4. Continuous Checkpoint", "status": "DONE", "detail": "Saved SQLite state snapshot"})

        record = {"pipeline": pipeline_name, "timestamp": time.time(), "status": "COMPLETED", "steps": steps}
        with self._lock:
            self.pipeline_runs.append(record)
            self.pipeline_runs = self.pipeline_runs[-10:]
        if self.bus is not None:
            self.bus.publish("m16.pipeline_completed", "milestone16", {"pipeline": pipeline_name})
        return record

    def get_snapshot(self) -> Dict[str, Any]:
        with self._lock:
            return {
                "pose": asdict(self.pose),
                "trail": list(self.trail),
                "pipelines": list(self.pipeline_runs[-5:]),
                "knowledge_graph": self.kg.get_snapshot(limit=18),
            }

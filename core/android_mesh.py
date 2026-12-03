import hmac, os, secrets, threading, time
from dataclasses import dataclass, asdict
from typing import Any, Dict, List, Optional

@dataclass
class MeshNode:
    node_id: str
    device_name: str
    platform: str = "android"
    battery_pct: float = 100.0
    ip_addr: str = "127.0.0.1"
    last_seen: float = 0.0
    capabilities: List[str] = None

    def __post_init__(self):
        if self.capabilities is None:
            self.capabilities = ["overlay", "mic", "notifications"]

class AndroidMeshBridge:
    """Local LAN/Termux mesh coordinator linking Android overlay nodes to the macOS workstation."""

    def __init__(self, bus, token: Optional[str] = None, stale_after_sec: float = 45.0):
        self.bus = bus
        self.token = token or os.getenv("AUREN_MESH_TOKEN") or secrets.token_hex(16)
        self.stale_after_sec = stale_after_sec
        self._lock = threading.Lock()
        self._nodes: Dict[str, MeshNode] = {}

    def verify_token(self, provided_token: Optional[str]) -> bool:
        if not provided_token:
            return False
        return hmac.compare_digest(str(provided_token), self.token)

    def register_heartbeat(
        self,
        node_id: str,
        device_name: str = "Android-Overlay",
        battery_pct: float = 100.0,
        ip_addr: str = "127.0.0.1",
        capabilities: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        now = time.time()
        with self._lock:
            node = self._nodes.get(node_id)
            if node is None:
                node = MeshNode(
                    node_id=node_id,
                    device_name=device_name,
                    battery_pct=float(battery_pct),
                    ip_addr=ip_addr,
                    last_seen=now,
                    capabilities=capabilities or ["overlay", "mic", "notifications"],
                )
                self._nodes[node_id] = node
            else:
                node.device_name = device_name or node.device_name
                node.battery_pct = float(battery_pct)
                node.ip_addr = ip_addr or node.ip_addr
                node.last_seen = now
                if capabilities is not None:
                    node.capabilities = capabilities
            snap = asdict(node)

        self.bus.publish("mesh.heartbeat", "android_mesh", snap)
        return snap

    def list_nodes(self) -> List[Dict[str, Any]]:
        now = time.time()
        out = []
        with self._lock:
            for node in self._nodes.values():
                d = asdict(node)
                d["online"] = (now - node.last_seen) <= self.stale_after_sec
                out.append(d)
        return out

    def get_snapshot(self) -> Dict[str, Any]:
        nodes = self.list_nodes()
        return {
            "online_count": sum(1 for n in nodes if n["online"]),
            "total_nodes": len(nodes),
            "nodes": nodes,
        }

import os, json, time, math, socket, hashlib, threading
from typing import Callable
from core.parasitic_slam import ParasiticSpatialMirror

SWARM_PORT = int(os.getenv("AUREN_SWARM_PORT", "8767"))
NODE_ID = hashlib.blake2b(socket.gethostname().encode(), digest_size=4).hexdigest()


class SwarmCuriosityEngine:
    """v10.1: Multi-organism UDP broadcast mesh + intrinsic curiosity frontier planner."""

    def __init__(self, node_id: str = NODE_ID):
        self.node_id = node_id
        self.peers: dict[str, dict] = {}
        self._mesh_running = False

    def build_beacon(self, slam: ParasiticSpatialMirror, mode: str) -> bytes:
        payload = {
            "proto": "AUREN_V10_SWARM",
            "node_id": self.node_id,
            "ts": round(time.time(), 2),
            "mode": mode,
            "pose": slam.pose,
            "place_cells": slam.place_cells,
        }
        return json.dumps(payload).encode("utf-8")

    def ingest_peer_beacon(self, raw_bytes: bytes, slam: ParasiticSpatialMirror) -> dict:
        try:
            msg = json.loads(raw_bytes.decode("utf-8"))
        except Exception:
            return {"merged": 0}
        if msg.get("proto") != "AUREN_V10_SWARM" or msg.get("node_id") == self.node_id:
            return {"merged": 0}

        pid = msg["node_id"]
        self.peers[pid] = {
            "last_seen": round(time.time(), 2),
            "mode": msg.get("mode", "UNKNOWN"),
            "pose": msg.get("pose", {}),
        }

        merged = 0
        for cell_id, cell_data in msg.get("place_cells", {}).items():
            if cell_id not in slam.place_cells:
                slam.place_cells[cell_id] = cell_data
                merged += 1
            else:
                local = slam.place_cells[cell_id]
                for sig in cell_data.get("signatures", []):
                    if sig not in local["signatures"]:
                        local["signatures"] = (local["signatures"] + [sig])[-8:]
                        merged += 1
        if merged > 0:
            slam.save_map()
        return {"peer_id": pid, "merged": merged, "total_cells": len(slam.place_cells)}

    def plan_curiosity_frontier(self, slam: ParasiticSpatialMirror) -> dict:
        """Selects the least-visited adjacent grid frontier for intrinsic exploration."""
        gx = int(round(slam.pose["x"] / slam.cell_radius))
        gy = int(round(slam.pose["y"] / slam.cell_radius))

        candidates = []
        for dx, dy in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
            nx, ny = gx + dx, gy + dy
            cid = f"place_{nx}_{ny}"
            visits = slam.place_cells.get(cid, {}).get("visits", 0)
            target_x = round(nx * slam.cell_radius, 3)
            target_y = round(ny * slam.cell_radius, 3)
            heading = round(math.atan2(target_y - slam.pose["y"], target_x - slam.pose["x"]), 4)
            candidates.append((visits, cid, target_x, target_y, heading))

        candidates.sort(key=lambda item: item[0])
        best_visits, best_cid, tx, ty, yaw_target = candidates[0]
        novelty_score = round(1.0 / (1.0 + best_visits), 3)

        return {
            "target_cell": best_cid,
            "target_xy": [tx, ty],
            "target_yaw_rad": yaw_target,
            "novelty_score": novelty_score,
            "suggested_twist": {
                "linear_x": 0.15,
                "angular_z": round(max(-0.6, min(0.6, yaw_target - slam.pose["yaw"])), 3),
            },
        }

    def start_udp_mesh(
        self,
        slam: ParasiticSpatialMirror,
        mode_fn: Callable[[], str] = lambda: "HOMEOSTATIC_OPTIMAL",
        port: int = SWARM_PORT,
        broadcast_interval: float = 5.0,
    ) -> None:
        if self._mesh_running:
            return
        self._mesh_running = True

        def _rx_loop():
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                sock.bind(("0.0.0.0", port))
            except Exception:
                return
            while self._mesh_running:
                try:
                    data, _ = sock.recvfrom(8192)
                    self.ingest_peer_beacon(data, slam)
                except Exception:
                    time.sleep(0.2)

        def _tx_loop():
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            while self._mesh_running:
                try:
                    pkt = self.build_beacon(slam, mode_fn())
                    sock.sendto(pkt, ("255.255.255.255", port))
                except Exception:
                    pass
                time.sleep(broadcast_interval)

        threading.Thread(target=_rx_loop, name="auren-swarm-rx", daemon=True).start()
        threading.Thread(target=_tx_loop, name="auren-swarm-tx", daemon=True).start()


if __name__ == "__main__":
    slam = ParasiticSpatialMirror()
    eng = SwarmCuriosityEngine()
    print(json.dumps({"node_id": eng.node_id, "frontier": eng.plan_curiosity_frontier(slam)}, indent=2))

import asyncio
import json
from core.dream_consolidator import DreamConsolidator
from core.metabolic_governor import MetabolicGovernor
from core.parasitic_slam import ParasiticSpatialMirror


async def autonomic_heartbeat(interval_sec: float = 15.0) -> None:
    governor = MetabolicGovernor()
    dreamer = DreamConsolidator()
    slam = ParasiticSpatialMirror()
    adenosine = 0.1

    while True:
        policy = governor.evaluate_policy()
        charging = policy["vitals"]["charging"]
        adenosine = max(0.0, adenosine - 0.15) if charging else min(1.0, adenosine + 0.02)

        status = {
            "autonomic_mode": policy["mode"],
            "adenosine": round(adenosine, 3),
            "cortisol": policy["cortisol"],
            "max_dag_agents": policy["max_dag_agents"],
        }

        if dreamer.should_dream(adenosine=adenosine, charging=charging):
            status["dream_result"] = dreamer.run_sleep_cycle()
            adenosine = 0.05

        slam.save_map()
        print("[AUREN-V9]", json.dumps(status), flush=True)
        await asyncio.sleep(interval_sec)


if __name__ == "__main__":
    asyncio.run(autonomic_heartbeat())

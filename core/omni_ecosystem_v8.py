from core.cerebellum import CerebellarForwardModel
from core.mirror_system import MirrorNeuronSystem
from core.hippocampus_map import HippocampalSpatialMap
from core.spiking_cortex import SpikingLIFCortex
import asyncio
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

from core.hidden_robotics_bridge import HiddenRoboticsTriad
from core.latent_space import UnifiedLatentSpace
from core.online_neuroplasticity import LiveNeuroplasticityEngine

SIBLING_REPOS = [
    "a1b2c3",
    "Golden-Agent",
    "Hidden-Robotics",
    "AI-Research-Lab",
    "KrypticKode007-Holonomic-Sentience-Core",
    "-nkryptd",
    "Silent-failure-hunter-",
    "PatchPilot",
    "Bug-away",
    "Advanced-Ai-Model",
]


class OmniEcosystemV8:
    """Master v8.0.0 linker uniting all 10 KrypticKode007 repositories with
    Unified Multimodal Latent Space + Live Online Weight Adaptation."""

    def __init__(self, workspace_root: Optional[Path] = None):
        self.root = workspace_root or Path.home()
        self.linked_repos: Dict[str, str] = self._discover_and_mount_repos()
        self.latent = UnifiedLatentSpace(dim=64)
        self.plasticity = LiveNeuroplasticityEngine(dim=64, rank=4)
        self.spiking = SpikingLIFCortex(num_neurons=64)
        self.cerebellum = CerebellarForwardModel()
        self.mirror = MirrorNeuronSystem()
        self.hippocampus = HippocampalSpatialMap()
        self.triad = HiddenRoboticsTriad()

    def _discover_and_mount_repos(self) -> Dict[str, str]:
        status: Dict[str, str] = {}
        for repo in SIBLING_REPOS:
            repo_dir = Path.cwd() if repo == 'a1b2c3' else (Path.cwd() / 'modules' / repo if (Path.cwd() / 'modules' / repo).exists() else self.root / repo)
            if repo_dir.exists():
                if str(repo_dir) not in sys.path:
                    sys.path.insert(0, str(repo_dir))
                status[repo] = "linked"
            else:
                status[repo] = "standby_not_cloned"
        return status

    def clone_missing_repos_commands(self) -> List[str]:
        return [
            f"git clone https://github.com{repo}.git ~/{repo}"
            for repo, st in self.linked_repos.items()
            if st != "linked"
        ]

    async def unified_tick(
        self,
        vision_bytes: Optional[bytes] = None,
        imu_xyz: Optional[tuple] = None,
        signal_text: Optional[str] = None,
        reward: float = 0.6,
        speak_result: bool = False,
    ) -> Dict[str, Any]:
        # 1. Fuse raw senses directly in 64D latent space (no text bottleneck)
        fused = self.latent.fuse_modalities(
            vision_bytes=vision_bytes,
            imu_xyz=imu_xyz,
            signal_text=signal_text,
        )
        raw_vec = fused["latent_vector"]
        surprise = float(fused["latent_surprise"])

        # 2. Adapt live neural weights via reward-modulated Hebbian plasticity
        adapted_vec = self.plasticity.forward_adapt(raw_vec)
        body = self.triad.bridge.organism.sense_body()
        chem_mods = self.triad.bridge.organism.chemistry.step_metabolism(
            battery_pct=body.battery_pct,
            is_charging=body.is_charging,
            cpu_temp_c=body.cpu_temp_c,
            surprise=surprise,
            reward=reward,
            user_interacting=bool(signal_text),
        )
        plasticity_stats = self.plasticity.hebbian_step(
            raw_vec, reward=reward * chem_mods['learning_rate_mult']
        )

        # 3. Feed IMU into Hidden-Robotics 50Hz tilt E-Stop if present
        tilt_deg = None
        if imu_xyz is not None:
            tilt_deg = self.triad.ingest_gps_imu(0.0, 0.0, *imu_xyz)

        # 2.5 Fire 64-neuron Leaky Integrate-and-Fire (LIF) biological spiking layer
        chem_levels = self.triad.bridge.organism.chemistry.levels
        spike_stats = self.spiking.step(
            adapted_vec,
            glutamate=chem_levels.glutamate,
            gaba=chem_levels.gaba,
        )

        # 3.5 Auto-trigger Adenosine sleep consolidation + REM dream replay when charging
        sleep_pruned = 0
        if chem_mods.get("sleep_recommended") and body.is_charging:
            # REM Dream Replay: reinforce top memories through Hebbian weights offline
            for dream in self.triad.bridge.runtime.recall_context(adapted_vec, top_k=3):
                self.plasticity.hebbian_step(adapted_vec, reward=0.35)
            self.plasticity.prune_synapses(threshold=0.008)
            sleep_pruned = self.triad.bridge.organism.consolidate_sleep_cycle(
                self.triad.bridge.runtime.memory
            )

        # 4. Store adapted latent vector in SQLite WAL ACT-R memory
        summary = signal_text or f"Multimodal latent tick ({','.join(fused['active_modalities'])})"
        self.triad.bridge.runtime.record_episode(summary, adapted_vec, role="latent_v8")

        # 5. Route through EmbodiedCognitiveOrganism + Golden-Agent DAG planner
        cognition = await self.triad.bridge.process_sensory_tick(
            source="+".join(fused["active_modalities"]) or "latent",
            content=summary,
            urgency=min(1.0, 0.35 + surprise),
            surprise=surprise,
            speak_result=speak_result,
        )

        return {
            "version": "v8.0.0",
            "linked_repo_count": sum(1 for v in self.linked_repos.values() if v == "linked"),
            "linked_repos": self.linked_repos,
            "latent_surprise": surprise,
            "plasticity": plasticity_stats,
            "spiking_cortex": spike_stats,
            "mirror_system": self.mirror.observe_and_mirror(signal_text, adapted_vec),
            "cerebellum": {"gain_linear": self.cerebellum.gain_linear, "gain_angular": self.cerebellum.gain_angular},
            "hippocampus": {"active_place": self.hippocampus.active_place, "place_cells": len(self.hippocampus.place_cells)},
            "tilt_deg": round(tilt_deg, 2) if tilt_deg is not None else None,
            "neurochemistry": self.triad.bridge.organism.chemistry.snapshot(),
            "sleep_pruned_memories": sleep_pruned,
            "cognition": cognition,
        }

_GLOBAL_ECO_V8 = None

def get_global_ecosystem() -> OmniEcosystemV8:
    global _GLOBAL_ECO_V8
    if _GLOBAL_ECO_V8 is None:
        _GLOBAL_ECO_V8 = OmniEcosystemV8()
    return _GLOBAL_ECO_V8

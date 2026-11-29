import asyncio
from core.latent_space import UnifiedLatentSpace
from core.online_neuroplasticity import LiveNeuroplasticityEngine
from core.omni_ecosystem_v8 import OmniEcosystemV8


def test_unified_multimodal_latent_space():
    ls = UnifiedLatentSpace(dim=64)
    res1 = ls.fuse_modalities(
        vision_bytes=b"\xff\xd8\xff\xe0test_frame_bytes_12345",
        imu_xyz=(0.1, 0.0, 9.8),
        signal_text="patrol perimeter check",
    )
    assert len(res1["latent_vector"]) == 64
    assert set(res1["active_modalities"]) == {"vision", "imu", "signal"}


def test_live_online_neuroplasticity(tmp_path):
    engine = LiveNeuroplasticityEngine(
        weights_path=str(tmp_path / "weights.json"),
        modelfile_out=str(tmp_path / "Modelfile"),
        dim=64,
        rank=4,
    )
    vec = [0.125] * 64
    before = engine.forward_adapt(vec)
    stats = engine.hebbian_step(vec, reward=0.9)
    after = engine.forward_adapt(vec)

    assert stats["total_updates"] == 1
    assert stats["step_delta"] > 0
    assert before != after


def test_omni_ecosystem_v8_tick(tmp_path):
    eco = OmniEcosystemV8()
    eco.plasticity.weights_path = tmp_path / "w.json"
    eco.triad.bridge.runtime.memory.db_path = tmp_path / "v8.db"
    eco.triad.bridge.orchestrator = None  # Offline deterministic unit test

    out = asyncio.run(
        eco.unified_tick(
            vision_bytes=b"\xff\xd8\xff\xe0sample_camera_bytes",
            imu_xyz=(0.2, 0.1, 9.7),
            signal_text="inspect workspace",
            reward=0.8,
            speak_result=False,
        )
    )
    assert out["version"] == "v8.0.0"
    assert "a1b2c3" in out["linked_repos"]
    assert out["plasticity"]["total_updates"] == 1

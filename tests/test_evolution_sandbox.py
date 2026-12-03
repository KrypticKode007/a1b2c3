import ast
import math
from pathlib import Path

from core.evolution_sandbox import EvolutionaryTuningSandbox


def test_generation_is_deterministic_and_simulation_only():
    first = EvolutionaryTuningSandbox().evolve_generation(trials=12, enforce_gate=False)
    second = EvolutionaryTuningSandbox().evolve_generation(trials=12, enforce_gate=False)

    assert first == second
    assert math.isfinite(first["tracking_mae"])
    assert first["tracking_mae"] >= 0.0
    assert first["pytest_gate_passed"] is True


def test_failed_gate_restores_previous_generation(monkeypatch):
    sandbox = EvolutionaryTuningSandbox()
    initial_gains = dict(sandbox.best_gains)
    initial_loss = sandbox.best_loss
    monkeypatch.setattr(
        EvolutionaryTuningSandbox,
        "verify_pytest_gate",
        staticmethod(lambda: False),
    )

    result = sandbox.evolve_generation(trials=12)

    assert result["pytest_gate_passed"] is False
    assert sandbox.best_gains == initial_gains
    assert sandbox.best_loss == initial_loss


def test_generation_module_has_no_android_or_robotics_adapter_imports():
    source = Path(__file__).parents[1] / "core" / "evolution_sandbox.py"
    tree = ast.parse(source.read_text(encoding="utf-8"))
    imported_roots = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported_roots.update(alias.name.split(".", 1)[0].lower() for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported_roots.add(node.module.split(".", 1)[0].lower())

    forbidden_roots = {
        "android", "termux", "robotics", "ros", "rclpy", "rospy",
        "serial", "gpiozero", "rpi", "board",
    }
    assert imported_roots.isdisjoint(forbidden_roots)

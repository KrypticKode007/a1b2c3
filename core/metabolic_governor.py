import ast, glob, json, shutil, subprocess, resource, multiprocessing
from pathlib import Path

def read_android_vitals() -> dict:
    temps_c = []
    for zone in glob.glob("/sys/class/thermal/thermal_zone*/temp"):
        try:
            raw = float(Path(zone).read_text().strip())
            if 10.0 <= raw <= 120.0: temps_c.append(raw)
            elif 10000.0 <= raw <= 120000.0: temps_c.append(raw / 1000.0)
        except Exception:
            continue
    max_temp = max(temps_c) if temps_c else 38.0
    battery_pct, charging, source = 80, False, "fallback"

    if shutil.which("termux-battery-status"):
        try:
            bdata = json.loads(subprocess.check_output(["termux-battery-status"], timeout=1.0).decode())
            battery_pct = int(bdata.get("percentage", 80))
            charging = bdata.get("status", "").upper() in ("CHARGING", "FULL")
            source = "termux-api"
        except Exception:
            pass

    if source == "fallback":
        try:
            battery_pct = int(Path("/sys/class/power_supply/battery/capacity").read_text().strip())
            charging = Path("/sys/class/power_supply/battery/status").read_text().strip().upper() in ("CHARGING", "FULL")
            source = "sysfs"
        except Exception:
            pass

    return {"cpu_temp_c": round(max_temp, 1), "battery_pct": battery_pct, "charging": charging, "source": source}

def _ast_and_sandbox_check(source_code: str, conn) -> None:
    resource.setrlimit(resource.RLIMIT_CPU, (2, 2))
    try:
        tree = ast.parse(source_code)
        banned = {"os.system", "subprocess.Popen", "eval", "exec", "shutil.rmtree"}
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                name = ast.unparse(node.func) if hasattr(ast, "unparse") else ""
                if name in banned:
                    conn.send((False, f"Blocked call: {name}"))
                    return
        compile(tree, "<patch_candidate>", "exec")
        conn.send((True, "AST_VERIFIED"))
    except Exception as exc:
        conn.send((False, str(exc)))
    finally:
        conn.close()

class MetabolicGovernor:
    def evaluate_policy(self) -> dict:
        vitals = read_android_vitals()
        t_stress = max(0.0, min(1.0, (vitals["cpu_temp_c"] - 42.0) / 18.0))
        e_stress = 0.0 if vitals["charging"] else max(0.0, min(1.0, (30.0 - vitals["battery_pct"]) / 25.0))
        cortisol = round(max(t_stress, e_stress), 3)
        if cortisol >= 0.75:
            mode, agents, jit = "SURVIVAL_REFLEX", 0, False
        elif cortisol >= 0.40:
            mode, agents, jit = "CONSERVATIVE", 1, False
        else:
            mode, agents, jit = "HOMEOSTATIC_OPTIMAL", 3, True
        return {"mode": mode, "vitals": vitals, "cortisol": cortisol, "gaba_brake": round(cortisol * 0.9, 3), "max_dag_agents": agents, "allow_jit_forge": jit}

    def gate_and_verify_patch(self, patch_code: str) -> dict:
        policy = self.evaluate_policy()
        if not policy["allow_jit_forge"]:
            return {"approved": False, "reason": f"Suppressed by {policy['mode']}", "policy": policy}
        parent_conn, child_conn = multiprocessing.get_context("spawn").Pipe(duplex=False)
        p = multiprocessing.get_context("spawn").Process(target=_ast_and_sandbox_check, args=(patch_code, child_conn))
        p.start()
        child_conn.close()
        p.join(timeout=3)
        if p.is_alive():
            p.terminate()
            return {"approved": False, "reason": "Sandbox timeout"}
        ok, msg = parent_conn.recv() if parent_conn.poll() else (False, "No result")
        parent_conn.close()
        return {"approved": ok, "reason": msg, "policy": policy}

if __name__ == "__main__":
    print(json.dumps(MetabolicGovernor().evaluate_policy(), indent=2))

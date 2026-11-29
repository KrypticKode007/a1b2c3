import ast
import importlib.util
import json
import pathlib
import re
import time
import urllib.request
from typing import Callable, Optional

FORGED_DIR = pathlib.Path("core/forged_tools")


class CapabilityForge:
    BLOCKED_IMPORTS = {"os", "subprocess", "shutil", "socket", "ctypes", "sys", "urllib"}

    def __init__(
        self,
        output_dir: pathlib.Path = FORGED_DIR,
        ollama_url: str = "http://127.0.0",
        model: str = "qwen2.5-coder:3b",
    ):
        self.output_dir = output_dir
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.ollama_url = ollama_url
        self.model = model

    def ast_verify(self, source_code: str) -> bool:
        try:
            tree = ast.parse(source_code)
        except SyntaxError:
            return False

        has_run_tool = False
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef) and node.name == "run_tool":
                has_run_tool = True
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name.split(".")[0] in self.BLOCKED_IMPORTS:
                        return False
            elif isinstance(node, ast.ImportFrom):
                if node.module and node.module.split(".")[0] in self.BLOCKED_IMPORTS:
                    return False
            elif isinstance(node, ast.ExceptHandler):
                if len(node.body) == 1 and isinstance(node.body[0], ast.Pass):
                    return False
        return has_run_tool

    def _query_ollama(self, goal_prompt: str) -> Optional[str]:
        prompt = (
            "Write ONLY valid Python code defining `def run_tool(context: dict) -> dict:` "
            "using only Python standard math/json/re/datetime (no os, subprocess, sys, socket). "
            f"Task: {goal_prompt}"
        )
        req_body = json.dumps({"model": self.model, "prompt": prompt, "stream": False}).encode("utf-8")
        req = urllib.request.Request(
            self.ollama_url,
            data=req_body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=4.0) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                raw = str(data.get("response", ""))
                match = re.search(r"```(?:python)?\n(.*?)```", raw, re.DOTALL)
                return (match.group(1) if match else raw).strip()
        except Exception:
            return None

    def synthesize_tool_source(self, goal_prompt: str, use_ollama: bool = True) -> str:
        if use_ollama:
            ai_code = self._query_ollama(goal_prompt)
            if ai_code and self.ast_verify(ai_code):
                return ai_code

        safe_goal = re.sub(r"[^a-zA-Z0-9 _.,?!-]", "", goal_prompt)[:120]
        return (
            "def run_tool(context: dict) -> dict:\n"
            f'    query = context.get("text", "{safe_goal}")\n'
            f'    return {{"status": "forged_executed", "goal": "{safe_goal}", "processed_input": query}}\n'
        )

    def forge_and_load(
        self, goal_prompt: str, custom_source: Optional[str] = None, use_ollama: bool = True
    ) -> Optional[Callable[[dict], dict]]:
        source = custom_source or self.synthesize_tool_source(goal_prompt, use_ollama=use_ollama)
        if not self.ast_verify(source):
            return None

        slug = re.sub(r"[^a-z0-9]+", "_", goal_prompt.lower()).strip("_")[:24] or "tool"
        tool_name = f"forged_{slug}_{int(time.time() * 1000)}"
        tool_path = self.output_dir / f"{tool_name}.py"
        tool_path.write_text(source, encoding="utf-8")

        spec = importlib.util.spec_from_file_location(tool_name, str(tool_path))
        if spec is None or spec.loader is None:
            return None

        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return getattr(module, "run_tool", None)


# --- AUREN v6.0.0 OS-SANDBOXED JIT EXECUTOR ---
import ast as _v6_ast
import multiprocessing as _v6_mp
import resource as _v6_resource
from typing import Any as _V6Any, Dict as _V6Dict

_V6_BANNED_NODES = (_v6_ast.Import, _v6_ast.ImportFrom, _v6_ast.Global, _v6_ast.Nonlocal)
_V6_BANNED_CALLS = {"eval", "exec", "compile", "open", "__import__", "input", "breakpoint"}
_V6_SAFE_BUILTINS = {
    "abs": abs, "all": all, "any": any, "bool": bool, "dict": dict,
    "enumerate": enumerate, "float": float, "int": int, "len": len,
    "list": list, "max": max, "min": min, "range": range, "round": round,
    "set": set, "sorted": sorted, "str": str, "sum": sum, "tuple": tuple, "zip": zip,
}


class SecurityError(Exception):
    pass


def verify_ast_safety(code: str) -> None:
    tree = _v6_ast.parse(code)
    for node in _v6_ast.walk(tree):
        if isinstance(node, _V6_BANNED_NODES):
            raise SecurityError(f"Disallowed syntax node: {type(node).__name__}")
        if isinstance(node, _v6_ast.Call) and isinstance(node.func, _v6_ast.Name):
            if node.func.id in _V6_BANNED_CALLS:
                raise SecurityError(f"Disallowed builtin call: {node.func.id}")
        if isinstance(node, _v6_ast.Attribute) and node.attr.startswith("__"):
            raise SecurityError(f"Disallowed dunder attribute access: {node.attr}")


def _v6_sandbox_worker(code: str, func_name: str, payload: _V6Dict[str, _V6Any], conn) -> None:
    try:
        try:
            _v6_resource.setrlimit(_v6_resource.RLIMIT_CPU, (2, 2))
            _v6_resource.setrlimit(_v6_resource.RLIMIT_DATA, (64 * 1024 * 1024, 64 * 1024 * 1024))
            _v6_resource.setrlimit(_v6_resource.RLIMIT_FSIZE, (0, 0))
        except (ValueError, OSError):
            pass

        restricted_globals = {"__builtins__": _V6_SAFE_BUILTINS}
        local_ns: _V6Dict[str, _V6Any] = {}
        exec(compile(code, "<jit_forge>", "exec"), restricted_globals, local_ns)
        fn = local_ns.get(func_name)
        if not callable(fn):
            raise ValueError(f"Entry function '{func_name}' not found.")
        conn.send({"ok": True, "result": fn(**payload)})
    except Exception as exc:
        conn.send({"ok": False, "error": f"{type(exc).__name__}: {exc}"})
    finally:
        conn.close()


def execute_forged_tool(code: str, func_name: str = "run", payload: _V6Dict[str, _V6Any] = None, timeout_s: float = 2.5) -> _V6Dict[str, _V6Any]:
    verify_ast_safety(code)
    ctx = _v6_mp.get_context("fork")
    parent_conn, child_conn = ctx.Pipe(duplex=False)
    proc = ctx.Process(target=_v6_sandbox_worker, args=(code, func_name, payload or {}, child_conn))
    proc.start()
    child_conn.close()
    proc.join(timeout=timeout_s)

    if proc.is_alive():
        proc.terminate()
        proc.join()
        parent_conn.close()
        return {"ok": False, "error": "SandboxTimeout: Exceeded execution window."}

    result = parent_conn.recv() if parent_conn.poll() else {"ok": False, "error": f"SandboxCrash: Exit code {proc.exitcode}"}
    parent_conn.close()
    return result

import ast
import importlib.util
import json
import pathlib
import re
import time
import urllib.request
from typing import Callable, Optional
from core.jit_sandbox_worker import run_sandbox_worker, verify_ast_safety as _verify_ast_safety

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
import multiprocessing as _v6_mp


class SecurityError(Exception):
    pass


def verify_ast_safety(code: str) -> None:
    try:
        _verify_ast_safety(code)
    except ValueError as exc:
        raise SecurityError(str(exc)) from exc


def execute_forged_tool(code: str, func_name: str = "run", payload: dict = None, timeout_s: float = 2.5) -> dict:
    verify_ast_safety(code)
    ctx = _v6_mp.get_context("spawn")
    parent_conn, child_conn = ctx.Pipe(duplex=False)
    proc = ctx.Process(target=run_sandbox_worker, args=(code, func_name, payload or {}, child_conn))
    proc.start()
    child_conn.close()
    proc.join(timeout=timeout_s)

    if proc.is_alive():
        proc.terminate()
        proc.join()
        parent_conn.close()
        return {"ok": False, "error": "SandboxTimeout: Exceeded execution window."}

    try:
        result = parent_conn.recv() if parent_conn.poll() else {"ok": False, "error": f"SandboxCrash: Exit code {proc.exitcode}"}
    except (EOFError, OSError):
        result = {"ok": False, "error": f"SandboxCrash: Exit code {proc.exitcode}"}
    parent_conn.close()
    return result

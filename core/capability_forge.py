import ast
import multiprocessing as mp
import resource
from typing import Any, Dict

BANNED_NODES = (ast.Import, ast.ImportFrom, ast.Global, ast.Nonlocal)
BANNED_CALLS = {"eval", "exec", "compile", "open", "__import__", "input", "breakpoint"}
SAFE_BUILTINS = {
    "abs": abs, "all": all, "any": any, "bool": bool, "dict": dict,
    "enumerate": enumerate, "float": float, "int": int, "len": len,
    "list": list, "max": max, "min": min, "range": range, "round": round,
    "set": set, "sorted": sorted, "str": str, "sum": sum, "tuple": tuple, "zip": zip,
}


class SecurityError(Exception):
    pass


def verify_ast_safety(code: str) -> None:
    tree = ast.parse(code)
    for node in ast.walk(tree):
        if isinstance(node, BANNED_NODES):
            raise SecurityError(f"Disallowed syntax node: {type(node).__name__}")
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if node.func.id in BANNED_CALLS:
                raise SecurityError(f"Disallowed builtin call: {node.func.id}")
        if isinstance(node, ast.Attribute) and node.attr.startswith("__"):
            raise SecurityError(f"Disallowed dunder attribute access: {node.attr}")


def _sandbox_worker(code: str, func_name: str, payload: Dict[str, Any], conn) -> None:
    try:
        try:
            resource.setrlimit(resource.RLIMIT_CPU, (2, 2))
            resource.setrlimit(resource.RLIMIT_DATA, (64 * 1024 * 1024, 64 * 1024 * 1024))
            resource.setrlimit(resource.RLIMIT_FSIZE, (0, 0))
        except (ValueError, OSError):
            pass

        restricted_globals = {"__builtins__": SAFE_BUILTINS}
        local_ns: Dict[str, Any] = {}
        exec(compile(code, "<jit_forge>", "exec"), restricted_globals, local_ns)
        fn = local_ns.get(func_name)
        if not callable(fn):
            raise ValueError(f"Entry function '{func_name}' not found.")
        conn.send({"ok": True, "result": fn(**payload)})
    except Exception as exc:
        conn.send({"ok": False, "error": f"{type(exc).__name__}: {exc}"})
    finally:
        conn.close()


def execute_forged_tool(code: str, func_name: str = "run", payload: Dict[str, Any] = None, timeout_s: float = 2.5) -> Dict[str, Any]:
    verify_ast_safety(code)
    ctx = mp.get_context("fork")
    parent_conn, child_conn = ctx.Pipe(duplex=False)
    proc = ctx.Process(target=_sandbox_worker, args=(code, func_name, payload or {}, child_conn))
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

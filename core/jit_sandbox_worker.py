import ast
import resource


_BANNED_NODES = (ast.Import, ast.ImportFrom, ast.Global, ast.Nonlocal)
_BANNED_CALLS = {"eval", "exec", "compile", "open", "__import__", "input", "breakpoint"}
_SAFE_BUILTINS = {
    "abs": abs,
    "all": all,
    "any": any,
    "bool": bool,
    "dict": dict,
    "enumerate": enumerate,
    "float": float,
    "int": int,
    "len": len,
    "list": list,
    "max": max,
    "min": min,
    "range": range,
    "round": round,
    "set": set,
    "sorted": sorted,
    "str": str,
    "sum": sum,
    "tuple": tuple,
    "zip": zip,
}


def verify_ast_safety(code):
    tree = ast.parse(code)
    for node in ast.walk(tree):
        if isinstance(node, _BANNED_NODES):
            raise ValueError(f"Disallowed syntax node: {type(node).__name__}")
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if node.func.id in _BANNED_CALLS:
                raise ValueError(f"Disallowed builtin call: {node.func.id}")
        if isinstance(node, ast.Attribute) and node.attr.startswith("__"):
            raise ValueError(f"Disallowed dunder attribute access: {node.attr}")


def run_sandbox_worker(code, func_name, payload, conn):
    try:
        try:
            resource.setrlimit(resource.RLIMIT_CPU, (2, 2))
            resource.setrlimit(resource.RLIMIT_DATA, (64 * 1024 * 1024, 64 * 1024 * 1024))
            resource.setrlimit(resource.RLIMIT_FSIZE, (0, 0))
        except (ValueError, OSError):
            pass

        restricted_globals = {"__builtins__": _SAFE_BUILTINS}
        local_ns = {}
        exec(compile(code, "<jit_forge>", "exec"), restricted_globals, local_ns)
        fn = local_ns.get(func_name)
        if not callable(fn):
            raise ValueError(f"Entry function '{func_name}' not found.")
        conn.send({"ok": True, "result": fn(**payload)})
    except Exception as exc:
        conn.send({"ok": False, "error": f"{type(exc).__name__}: {exc}"})
    finally:
        conn.close()

import ast

BLOCKED_MODULES = {
    "os", "sys", "subprocess", "socket", "shutil", "pathlib",
    "ctypes", "importlib", "pty", "builtins", "urllib", "requests", "http"
}

BLOCKED_CALLS = {
    "eval", "exec", "compile", "__import__", "open", "input", "breakpoint"
}

class SecurityViolationError(Exception):
    pass

def validate_python_ast(code: str, allow_file_io: bool = False) -> None:
    """Parses LLM code into an Abstract Syntax Tree before container execution."""
    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        raise SecurityViolationError(f"SyntaxError in generated code: {e}")

    for node in ast.walk(tree):
        # Block dangerous imports: import os / from subprocess import Popen
        if isinstance(node, ast.Import):
            for alias in node.names:
                root_pkg = alias.name.split(".")[0]
                if root_pkg in BLOCKED_MODULES:
                    raise SecurityViolationError(f"Blocked module import: '{alias.name}'")

        elif isinstance(node, ast.ImportFrom):
            if node.module:
                root_pkg = node.module.split(".")[0]
                if root_pkg in BLOCKED_MODULES:
                    raise SecurityViolationError(f"Blocked module import: '{node.module}'")

        # Block dangerous builtins: eval(), exec(), __import__()
        elif isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name):
                func_name = node.func.id
                if func_name in BLOCKED_CALLS:
                    if func_name == "open" and allow_file_io:
                        continue
                    raise SecurityViolationError(f"Blocked builtin call: '{func_name}()'")
            elif isinstance(node.func, ast.Attribute):
                if node.func.attr in {"system", "popen", "spawn", "fork", "execve"}:
                    raise SecurityViolationError(f"Blocked attribute call: '.{node.func.attr}()'")
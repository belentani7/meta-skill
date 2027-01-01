"""Single policy-gated entrypoint for proposed operations; no tool side effects."""
import json
from pathlib import Path
try:
    from .guard import evaluate
except ImportError:
    from guard import evaluate

def preflight(action, inventory_path):
    inventory = json.loads(Path(inventory_path).read_text())
    names = [r["name"] for r in inventory["repositories"] if not r.get("archived")]
    return evaluate(action, names)

def prepare(action, inventory_path):
    decision = preflight(action, inventory_path)
    if not decision["allowed"]:
        raise PermissionError(json.dumps(decision["failures"]))
    return {"status": "authorized_for_external_executor", "action": action}

def execute_read(action, inventory_path, workspace):
    """Read-only execution from an explicitly trusted workspace; no network or shell."""
    prepare(action, inventory_path)
    if action["type"] != "read":
        raise PermissionError("Only read execution implemented")
    root = Path(workspace).resolve(strict=True)
    if not root.is_dir():
        raise ValueError("Invalid workspace")
    result = []
    for relative in action.get("paths", []):
        target = root.joinpath(relative)
        if target.is_symlink() or any(p.is_symlink() for p in target.parents if p != root and root in p.parents):
            raise PermissionError("Symlinks prohibited")
        resolved = target.resolve(strict=True)
        if not resolved.is_relative_to(root) or not resolved.is_file():
            raise PermissionError("Path outside approved workspace or not a file")
        # Return metadata only; do not disclose contents or execute code.
        result.append({"path": relative, "bytes": resolved.stat().st_size})
    return {"status": "executed_read_only", "files": result}

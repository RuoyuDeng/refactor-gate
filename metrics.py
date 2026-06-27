#!/usr/bin/env python3
"""refactor-gate static triage — dependency-free (stdlib + git only).

Emits JSON on stdout: Size, Churn, and the magnitude of internal python coupling
as *evidence* for the Coupling axis (the agent calibrates by reading the code).
SKILL.md bands the mechanical axes from this and scores the semantic ones.

Usage: metrics.py <path> [churn_window_days=90]
"""
import ast
import json
import os
import subprocess
import sys
from collections import defaultdict

SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__",
             "dist", "build", ".next", ".mypy_cache"}


def run_git(path, *args):
    try:
        r = subprocess.run(["git", "-C", path, *args],
                           capture_output=True, text=True, timeout=30)
        return r.stdout if r.returncode == 0 else None
    except Exception:
        return None


def list_files(path, git):
    if git:
        out = run_git(path, "ls-files")          # tracked files under <path> only
        if out is not None:
            return [os.path.join(path, f) for f in out.splitlines() if f]
    files = []
    for root, dirs, names in os.walk(path):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        files.extend(os.path.join(root, n) for n in names)
    return files


def count_loc(fp):
    try:
        with open(fp, "rb") as f:
            data = f.read()
    except OSError:
        return None
    if b"\x00" in data:                          # crude binary sniff
        return None
    return data.decode("utf-8", "replace").count("\n") + 1


def size_metrics(files, path):
    total = count = 0
    longest = {"path": None, "loc": 0}
    for fp in files:
        loc = count_loc(fp)
        if loc is None:
            continue
        total += loc
        count += 1
        if loc > longest["loc"]:
            longest = {"path": os.path.relpath(fp, path), "loc": loc}
    return {"total_loc": total, "file_count": count, "longest_file": longest}


def churn_metrics(path, git, window):
    if not git:
        return {"is_git": False, "window_days": window, "commits": 0, "hot_files": []}
    since = f"--since={window}.days.ago"
    # `-- .` scopes history to this subtree (git -C only sets cwd, not scope).
    commits = run_git(path, "log", since, "--oneline", "--", ".") or ""
    names = run_git(path, "log", since, "--name-only", "--pretty=format:", "--", ".") or ""
    freq = defaultdict(int)
    for line in names.splitlines():
        if line.strip():
            freq[line.strip()] += 1
    hot = sorted(freq.items(), key=lambda kv: kv[1], reverse=True)[:5]
    return {"is_git": True, "window_days": window,
            "commits": sum(1 for l in commits.splitlines() if l), "hot_files": hot}


def py_coupling(path, files):
    """Magnitude of internal python coupling. `internal` = an import whose
    top-level name is one of the project's own package dirs or module stems
    (so same-dir `import foo` and relative imports both count). Precise cycle /
    blast-radius is left to the agent's read; this only sizes the coupling."""
    pyfiles = [f for f in files if f.endswith(".py")]
    if not pyfiles:
        return {"language": None, "modules": 0, "max_fan_out": 0,
                "internal_edges": 0, "note": "no python files — grep imports + read"}
    internal = {e for e in (os.listdir(path) if os.path.isdir(path) else [])
                if e not in SKIP_DIRS and os.path.isdir(os.path.join(path, e))}
    internal |= {os.path.basename(f)[:-3] for f in pyfiles}
    internal.discard("__init__")

    max_fan = total = 0
    for fp in pyfiles:
        try:
            with open(fp, encoding="utf-8", errors="replace") as fh:
                tree = ast.parse(fh.read())
        except (SyntaxError, OSError, ValueError):
            continue
        targets = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                if node.level:                       # relative import → internal
                    targets.add(node.module or "(pkg)")
                elif node.module and node.module.split(".")[0] in internal:
                    targets.add(node.module.split(".")[0])
            elif isinstance(node, ast.Import):
                for a in node.names:
                    if a.name.split(".")[0] in internal:
                        targets.add(a.name.split(".")[0])
        max_fan = max(max_fan, len(targets))
        total += len(targets)
    return {"language": "python", "modules": len(pyfiles), "max_fan_out": max_fan,
            "internal_edges": total, "note": "magnitude only — calibrate by reading"}


def main():
    if len(sys.argv) < 2:
        sys.exit("usage: metrics.py <path> [churn_window_days=90]")
    path = os.path.abspath(sys.argv[1])
    if not os.path.isdir(path):
        sys.exit(f"not a directory: {path}")
    window = int(sys.argv[2]) if len(sys.argv) > 2 else 90

    git = run_git(path, "rev-parse", "--is-inside-work-tree") is not None
    files = list_files(path, git)

    tops = {p.split(os.sep)[0] for f in files
            for p in [os.path.relpath(f, path)]
            if os.sep in p and p.split(os.sep)[0] not in SKIP_DIRS}
    coupling = py_coupling(path, files)
    result = {
        "path": path,
        "size": size_metrics(files, path),
        "churn": churn_metrics(path, git, window),
        "coupling": coupling,
        "collection": {
            "top_level_dirs": len(tops),
            "internal_python_edges": coupling["internal_edges"],
            "smell": len(tops) >= 5 and coupling["internal_edges"] == 0,
        },
    }
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()

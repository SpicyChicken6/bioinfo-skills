"""Read-only indicators for wiki review. No scanning run directories or inferring acceptance."""

import errno
import hashlib
import json
import os
from pathlib import Path
import re
from urllib.parse import unquote


LINK = re.compile(r"\]\(\s*(?:<([^>]+)>|([^\s)]+))")
TABLE = re.compile(r"""\{\{<\s*(?:tsv|csv)\s+(?:"([^"]+)"|'([^']+)'|([^\s>]+))""")
RUN = re.compile(r"(?im)^#{2,6}\s+[^\n]*(?:\b\d{4}-\d{2}-\d{2}\b|\brun[-_ ]?\d+\b)")
OUTPUT = re.compile(r"(?ims)^##[ \t]+outputs?[ \t]*\n(.*?)(?=^#{1,2}[ \t]|\Z)")
WORKFLOW_ID = re.compile(r"(?i)workflow(?: task)? id[\s*:`-]+([\w-]+)")


def local_path(root, path):
    """Reject paths outside the project, hidden trees and symbolic links before reading."""
    path = Path(os.path.abspath(path))
    if not path.is_relative_to(root):
        return None
    current = root
    for part in path.relative_to(root).parts:
        current /= part
        if part.startswith(".") or part.casefold() in {"secrets", "credentials"} or current.is_symlink():
            return None
    return current


def _children(path):
    return path.iterdir() if not path.is_symlink() and path.is_dir() else ()


def _provenance_record(name):
    """Allow only relative links to recorded versions, never whole environments."""
    path = Path(name.casefold())
    if path.is_absolute() or any(c in name for c in ":*?[]\\"):
        return False
    if re.search(r"(?:^|[./_-])(?:caches?|credentials?|passwords?|secrets?|tokens?)(?:[./_-]|$)", str(path)):
        return False
    path = Path(os.path.normpath(path))
    return (path.name in {"pixi.lock", "environment.yaml", "environment.yml", "readme.md"}
            or ("logs" in path.parts and path.suffix in {".log", ".txt", ".out"}))


def _digest(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True, default=str).encode()).hexdigest()


def _fingerprint(path, cited):
    if not path.is_file():
        return None
    info = path.stat()
    if not cited and ("raw" in path.parts or info.st_size > 16 * 1024 * 1024):
        return _digest([info.st_size, info.st_mtime_ns])
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def snapshot(report: Path, workflow: dict) -> dict:
    """Collect only local paths, hashes, run counts and workflow identifiers/status."""
    report = report.absolute()
    root = report.parents[1]
    if not local_path(root, report):
        raise ValueError("Expected a project-local report directory")
    tasks = {t["id"]: t for t in workflow.get("tasks", [])}
    checks, owners, files, task_paths = {}, {}, {}, {}

    def record(label, value, task=None):
        checks[label] = value
        if task:
            owners.setdefault(label, []).append(task)

    def track(base, name, kind, task=None):
        if not name or "://" in name or "\0" in name or (kind == "input" and any(c in name for c in "*?[]")):
            return
        try:
            path = local_path(root, base / name)
            # Workflow inputs may be prose, including long descriptions.
            if not path or (kind in {"input", "provenance"} and not path.is_file()):
                return
        except OSError as error:
            if kind in {"input", "provenance"} and error.errno == errno.ENAMETOOLONG:
                return
            raise
        kinds, ids = files.setdefault(path, (set(), set()))
        kinds.add(kind)
        if task:
            ids.add(task)

    def read(path, task=None):
        if local_path(root, path) and path.is_file():
            text = path.read_text(encoding="utf-8")
            record(path.relative_to(root).as_posix(), _digest(text), task)
            return text
        return ""

    read(root / "README.md")
    for name in ("wiki.py", "wiki_changes.py", "wiki_tables.py", "style.css", "report.js", "tables.js"):
        read(root / "scripts/biofolder-wiki" / name)
    fonts = root / "scripts/biofolder-wiki/fonts"
    if local_path(root, fonts):
        for path in _children(fonts):
            if path.suffix == ".woff" or path.name == "LICENSE":
                track(fonts, path.name, "report font")
    read(report / "_quarto.yml")
    read(report / "README.md")
    for path in [report / "index.qmd", *_children(report / "sections")]:
        if path.suffix != ".qmd":
            continue
        text = read(path)
        links = LINK.findall(text)
        if path.name == "95-software.qmd":
            for match in links:
                name = unquote("".join(match).split("#", 1)[0])
                if _provenance_record(name):
                    track(report, name, "provenance")
        for match in [*links, *TABLE.findall(text)]:
            name = "".join(match)
            if Path(name).suffix.lower() in (".png", ".svg", ".csv", ".tsv"):
                track(report, name, "cited evidence")

    record("workflow metadata", _digest([{k: v for k, v in workflow.items() if k != "tasks"}, list(tasks)]))
    for key, task in tasks.items():
        record(f"task status {key}", task.get("status", "todo"), key)
        record(f"task plan {key}", _digest({k: v for k, v in task.items() if k != "status"}), key)
        for name in task.get("inputs", []):
            track(report.parent, name, "input", key)

    for module in _children(root / "modules"):
        if module.is_symlink() or not module.is_dir() or module.name.startswith("."):
            continue
        for folder in _children(module / "tasks"):
            if not local_path(root, folder) or not folder.is_dir():
                continue
            path = folder.relative_to(root).as_posix()
            text = read(folder / "README.md")
            match = WORKFLOW_ID.search(text)
            key = match[1] if match and match[1] in tasks else next(
                (k for k, t in tasks.items() if f"{path}/README.md" in (t.get("notes") or "")), None)
            if key:
                task_paths[folder] = key
            output = OUTPUT.search(text)
            if output:
                links = ["".join(link) for link in LINK.findall(output[1])]
                record(f"Output links in {path}", _digest(links), key)
                for name in links:
                    track(folder, unquote(name.split("#")[0]), "linked output", key)
            read(folder / "agent/docs/review.md", key)
            methods = read(folder / "agent/docs/methods.md", key)
            if methods:
                record(f"run count in {path}", len(RUN.findall(methods)), key)
                for link in LINK.findall(methods):
                    name = "".join(link).split("#", 1)[0]
                    if re.fullmatch(r"runs/run-[0-9]{3,}/report\.md", name):
                        track(folder / "agent/docs", name, "run report", key)
                # Older projects kept outcomes and caveats in the methods record.
                caveats = [s for s in methods.splitlines() if "caveat" in s.lower()]
                record(f"caveats in {path}", _digest(caveats), key)

    for path, (kinds, ids) in files.items():
        name = path.relative_to(root).as_posix()
        label = f"{'/'.join(sorted(kinds))} {name}"
        checks[label] = _fingerprint(path, "cited evidence" in kinds)
        ids.update(task_paths[p] for p in path.parents if p in task_paths)
        owners[label] = sorted(ids)
    return {"checks": checks, "owners": owners,
            "deps": {k: t.get("depends_on", []) for k, t in tasks.items()}}


def changes(before: dict, after: dict) -> list[str]:
    """Describe differences and potential downstream impact since the last successful render."""
    if not before:
        return ["No previous wiki snapshot. Review current sources before the first render."]
    old, new = before["checks"], after["checks"]
    lines, affected = [], set()
    for name in sorted(old.keys() | new.keys()):
        if name in old and name in new and old[name] == new[name]:
            continue
        action = "Added" if name not in old else "Removed" if name not in new else "Changed"
        if name in new and new[name] is None:
            action = "Missing"
        detail = ""
        if name in old and name in new and name.startswith(("task status ", "run count ")):
            detail = f" ({old[name]} → {new[name]})"
        lines.append(f"{action} {name}{detail}")
        for source in (before, after):
            affected.update(source["owners"].get(name, ()))
    downstream = set()
    while True:
        more = {k for k, deps in after["deps"].items() if affected.intersection(deps)} - downstream
        if not more:
            break
        downstream.update(more)
        affected.update(more)
    if downstream:
        lines.append("Review downstream tasks: " + ", ".join(sorted(downstream)))
    return lines

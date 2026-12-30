"""Local Quarto report tools. Run from the project root, usually via Pixi."""

import argparse
from collections import Counter
from datetime import date
import hashlib
from graphlib import TopologicalSorter
from html import escape
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from urllib.parse import unquote
from tempfile import NamedTemporaryFile, TemporaryDirectory

import yaml

from wiki_changes import changes, local_path, snapshot
from wiki_tables import expand_tables

HERE = Path(__file__).resolve().parent
STATE = ".wiki-state.json"
INCLUDE = re.compile(r"^\s*\{\{<\s*include\s+(sections/[\w.-]+\.qmd)\s*>\}\}\s*$", re.M)
IMAGE = re.compile(r"(!\[[^\]\n]*\]\()(<[^>\n]+>|[^)\s]+)(\))")
STATUS = {"todo": "To do", "in_progress": "In progress", "done": "Done", "blocked": "Blocked"}


def is_wiki(folder):
    """Recognize bundled wikis even if their author guide has been customized."""
    readme = folder / "README.md"
    if not readme.is_symlink() and readme.is_file():
        with readme.open("rb") as stream:
            if stream.readline(128).startswith(b"# Biofolder project wiki"):
                return True
    # A generic Quarto project can also have index.qmd, _quarto.yml and sections/.
    sections = folder / "sections"
    if sections.is_symlink():
        return False
    return any(not marker.is_symlink() and marker.is_file()
               for marker in (folder / STATE, sections / "03-workflow.qmd"))


def wiki_directory(root):
    """Use an existing wiki in place. New wikis go in docs/wiki/."""
    preferred, legacy = root / "docs/wiki", root / "docs/report"
    if any(path.is_symlink() for path in (root / "docs", preferred, legacy)):
        raise ValueError("Refusing a symlinked wiki directory")
    if is_wiki(legacy):
        if is_wiki(preferred):
            raise ValueError("Found wikis in both docs/wiki/ and docs/report/. "
                             "Resolve which wiki to keep active before proceeding.")
        return legacy
    return preferred


def init(report):
    """Scaffold only in an empty destination. Never mix in an existing site's hooks."""
    if report.exists() and any(report.iterdir()):
        if is_wiki(report):
            print(f"Already initialized. Preserved {report}")
            return
        raise ValueError(f"Existing report at {report}. Follow its own instructions.")
    shutil.copytree(HERE / "template", report, dirs_exist_ok=True)
    print(f"Initialized {report}. Read README.md and curate sections before rendering.")


def workflow_table(workflow):
    tasks = workflow["tasks"]
    by_id = {task["id"]: task for task in tasks}
    if len(by_id) != len(tasks) or any(not re.fullmatch(r"[A-Za-z0-9][\w-]{0,63}", key)
                                      for key in by_id):
        raise ValueError("Expected unique Research Flow task IDs")
    if not tasks:
        return "No tasks are recorded in the workflow."
    order = TopologicalSorter({key: task.get("depends_on", []) for key, task in by_id.items()})
    level = {}
    rows = []
    for key in order.static_order():
        if key not in by_id:
            raise ValueError(f"Missing dependency {key}")
        task = by_id[key]
        deps = task.get("depends_on", [])
        level[key] = 1 + max((level[d] for d in deps), default=0)
        links = ", ".join(f'<a href="#task-{d}">{d}</a>' for d in deps)
        status = task.get("status", "todo")
        title = escape(task["title"]).replace("{", "&#123;").replace("`", "&#96;")
        rows.append(f'<tr id="task-{key}" data-stage="{level[key]}">'
                    f'<th scope="row">{title}<small>{key}</small></th>'
                    f'<td class="{status}">{STATUS[status]}</td><td>{links or "None"}</td></tr>')
    return '\n'.join(['```{=html}', '<div id="workflow" class="wiki-table-scroll" tabindex="0">',
                      '<table data-quarto-disable-processing="true" aria-label="Recorded task status and dependencies">',
                      '<thead><tr><th>Task</th><th>Status</th><th>Depends on</th></tr></thead>',
                      '<tbody>', *rows, '</tbody></table></div>', '```'])


def prepare(report, workflow, figures):
    """Expand only the documented local shortcodes. Keep originals untouched."""
    source = (report / "index.qmd").read_text(encoding="utf-8")

    def section(match):
        path = report / match[1]
        if not local_path(report, path):
            raise ValueError(f"Section outside report: {path}")
        return "\n\n" + path.read_text(encoding="utf-8") + "\n\n"

    def image(match):
        name = match[2].strip("<>")
        root = report.parents[1]
        path = local_path(root, report / name)
        if (Path(name).is_absolute() or path is None
                or path.suffix.lower() not in {".png", ".svg"} or not path.is_file()):
            raise ValueError(f"Missing or unsupported project figure: {name}")
        filename = figures.setdefault(path, f"plot-{len(figures)}{path.suffix.lower()}")
        return match[1] + filename + match[3]

    source = INCLUDE.sub(section, source)
    source = IMAGE.sub(image, source)
    ids = re.findall(r"\{#((?:fig|tbl|sec)-[\w-]+)", source)
    missing = set(re.findall(r"@((?:fig|tbl|sec)-[\w-]+)", source)) - set(ids)
    duplicates = sorted(key for key, count in Counter(ids).items() if count > 1)
    if missing or duplicates:
        raise ValueError(f"Duplicate labels: {duplicates}. Unresolved references: {sorted(missing)}")
    for name in re.findall(r"\]\(([^)\s]+\.md)(?:#[^)]+)?\)", source):
        if "://" not in name:
            path = local_path(report.parents[1], report / unquote(name))
            if not path or not path.is_file():
                raise ValueError(f"Missing or unsupported documentation link: {name}")
    known = {task["id"] for task in workflow["tasks"]}
    for header in re.findall(r"^#{1,6} .+$", source, re.M):
        if "data-updated=" in header:
            updated = re.search(r'data-updated="(\d{4}-\d{2}-\d{2})"', header)
            if not updated:
                raise ValueError(f'Use data-updated="YYYY-MM-DD" in {header}')
            date.fromisoformat(updated[1])
        if "data-evidence=" in header and not re.search(
                r'data-evidence="(summarized|preliminary|validated|superseded)"', header):
            raise ValueError(f"Check the evidence label in {header}")
        if "data-tasks=" not in header:
            continue
        match = re.search(r'data-tasks="([^"]+)"', header)
        if not match:
            raise ValueError(f'Use double-quoted data-tasks="id" in {header}')
        if match[1] == "none":
            continue
        ids = [key.strip() for key in match[1].split(",")]
        if not set(ids) <= known or len(ids) != len(set(ids)) or "{{< workflow >}}" not in source:
            raise ValueError(f"Check section task IDs and workflow block: {match[1]}")
    source = source.replace("{{< workflow >}}", workflow_table(workflow))
    source = expand_tables(source, report)
    if "{{<" in source or re.search(r"^---\s*$\n\w[\w-]*:", source, re.M):
        raise ValueError("Use supported standalone shortcodes and keep metadata in _quarto.yml")
    return source


class Audit(HTMLParser):
    """Check the final page, since Quarto filters can log errors and still exit zero."""

    def __init__(self):
        super().__init__()
        self.ids = set()
        self.targets = set()
        self.skip = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in ("script", "style", "code", "pre"):
            self.skip = True
        if "id" in attrs:
            self.ids.add(attrs["id"])
        href = attrs.get("href") or ""
        if href.startswith(("#sec-", "#fig-", "#tbl-")):
            self.targets.add(href[1:])
        url = href if tag == "link" and attrs.get("rel") == "stylesheet" else attrs.get("src")
        if url and not url.startswith("data:"):
            raise ValueError(f"Resource was not embedded: {url[:100]}")

    def handle_endtag(self, tag):
        if tag in ("script", "style", "code", "pre"):
            self.skip = False

    def handle_data(self, data):
        if not self.skip and re.search(r"\?(?:@[\w-]+|(?:fig|tbl|sec)-[\w-]+)", data):
            raise ValueError(f"Unresolved cross-reference: {data[:100]}")

    def validate(self, html):
        self.feed(html)
        self.close()
        if self.targets - self.ids or "</html>" not in html.lower():
            raise ValueError(f"Incomplete HTML or missing anchors: {self.targets - self.ids}")


def configuration(report, workflow):
    config = yaml.safe_load((report / "_quarto.yml").read_text(encoding="utf-8"))
    if (set(config) - {"title", "subtitle", "format", "execute", "project", "lang"}
            or config["project"] != {"type": "default", "render": ["index.qmd"]}
            or config["execute"] != {"enabled": False}
            or list(config["format"]) != ["html"]):
        raise ValueError("Use the local report config without hooks, extensions or execution")
    options = config["format"]["html"]
    defaults = yaml.safe_load((HERE / "template/_quarto.yml").read_text(encoding="utf-8"))
    expected = defaults["format"]["html"]
    required = ("output-file", "embed-resources", "include-after-body", "css", "toc")
    if (set(options) - set(expected) or any(options.get(k) != expected[k] for k in required)):
        raise ValueError("Keep the bundled standalone HTML settings and local assets")
    config.setdefault("title", workflow["project"]["name"])
    return config


def render(config, source, figures):
    with TemporaryDirectory(prefix="biofolder-wiki-") as tmp:
        stage = Path(tmp)
        (stage / "_quarto.yml").write_text(yaml.safe_dump(config, allow_unicode=True), encoding="utf-8")
        (stage / "index.qmd").write_text(source, encoding="utf-8")
        for path, filename in figures.items():
            shutil.copyfile(path, stage / filename)
        shutil.copyfile(HERE / "style.css", stage / "style.css")
        (stage / "fonts").mkdir()
        for font in (HERE / "fonts").glob("*.woff"):
            shutil.copyfile(font, stage / "fonts" / font.name)
        license_text = (HERE / "fonts/LICENSE").read_text(encoding="utf-8")
        js = "\n".join((HERE / name).read_text(encoding="utf-8") for name in ("report.js", "tables.js"))
        (stage / "scripts.html").write_text(
            f'<template id="source-sans-pro-license">{escape(license_text)}</template>\n'
            f"<script>\n{js}\n</script>", encoding="utf-8")
        result = subprocess.run([os.environ.get("QUARTO_BIN", "quarto"), "render", "--no-execute"],
                                cwd=stage, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                encoding="utf-8", errors="replace")
        log = re.sub(r"\x1b\[[\d;]*m", "", result.stdout)
        if result.returncode or re.search(r"^\s*\[?ERROR\b|unresolved (cross-)?ref|Unable to resolve",
                                         log, re.I | re.M):
            raise ValueError(f"Quarto failed validation.\n{log}")
        print(log.strip())
        html = (stage / "report.html").read_text(encoding="utf-8")
        Audit().validate(html)
        return html.encode()


def save(path, content):
    with NamedTemporaryFile(dir=path.parent, prefix=".wiki-", delete=False) as out:
        out.write(content)
    os.replace(out.name, path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("init", "check", "render", "publish"))
    parser.add_argument("publisher", nargs="*", help="explicit uploader command after --")
    args = parser.parse_args()
    report = wiki_directory(Path.cwd())
    if args.command == "init":
        init(report)
        return
    state, output = report / STATE, report / "report.html"
    if state.is_symlink() or output.is_symlink():
        raise ValueError("Refusing linked report output or state")
    for name in ["index.qmd", "_quarto.yml", "../workflow.yaml"]:
        if not local_path(report.parent, report / name):
            raise ValueError(f"Refusing linked report source: {name}")
    previous = json.loads(state.read_text(encoding="utf-8")) if state.exists() else {}
    workflow = yaml.safe_load((report.parent / "workflow.yaml").read_text(encoding="utf-8"))
    current = snapshot(report, workflow)
    diff = changes(previous.get("sources", {}), current)
    for note in diff:
        print(note)
    if not diff:
        print("No tracked source changes since the last successful local render.")
    config = configuration(report, workflow)
    figures = {}
    source = prepare(report, workflow, figures)
    digest = hashlib.sha256(output.read_bytes()).hexdigest() if output.exists() else None
    if digest and digest != previous.get("sha256"):
        raise ValueError("Unrecognized or edited report.html. Preserve it separately before rendering.")
    if args.command == "check":
        if not digest:
            print("No local report.html. A render is needed.")
        return
    if args.command == "publish":
        if not args.publisher or not digest or current != previous.get("sources"):
            raise ValueError("Publishing requires a configured uploader and a current, verified render")
        subprocess.run([*args.publisher, str(output)], check=True)
        return
    html = render(config, source, figures)
    latest = yaml.safe_load((report.parent / "workflow.yaml").read_text(encoding="utf-8"))
    if snapshot(report, latest) != current:
        raise ValueError("Sources changed during render. Review and try again.")
    save(output, html)
    save(state, json.dumps({"sources": current, "sha256": hashlib.sha256(html).hexdigest()},
                           sort_keys=True).encode())
    print(output)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, OSError, TypeError, yaml.YAMLError, subprocess.CalledProcessError) as exc:
        sys.exit(f"Wiki error: {exc}")

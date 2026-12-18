"""Render a bounded selection from an existing result table, without running analyses."""

import csv
from decimal import Decimal
import heapq
from html import escape
from itertools import islice
from pathlib import Path
import re
import shlex

from wiki_changes import local_path


SHORTCODE = re.compile(r'^[ \t]*\{\{<\s*(?:tsv|csv)\s+(.+?)\s*>\}\}[ \t]*$', re.MULTILINE)
OPTIONS = {"columns", "labels", "digits", "sort", "order", "limit", "download"}
NUMBER = re.compile(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?")


def _parse(match, report):
    name, *args = shlex.split(match[1])
    root = report.resolve().parents[1]
    path = local_path(root, report.resolve() / name)
    if (Path(name).is_absolute() or path is None
            or path.suffix.lower() not in {".csv", ".tsv"} or not path.is_file()):
        raise ValueError(f"Expected an existing project-relative CSV or TSV: {name}")
    options = {}
    for arg in args:
        key, _, value = arg.partition("=")
        if key not in OPTIONS or key in options or not value:
            raise ValueError(f"Invalid or repeated table option: {arg}")
        options[key] = value
    return path, options


def table_paths(text: str, report: Path):
    for match in SHORTCODE.finditer(text):
        yield _parse(match, report)[0]


def _sort_key(value, descending):
    # Numeric values first and missing values last in both directions.
    value = value.strip()
    if NUMBER.fullmatch(value):
        return (2 if descending else 0, Decimal(value))
    if value.casefold() in {"", "na", "nan", "n/a", "null"}:
        return (0 if descending else 2, "")
    return (1, value.casefold())


def _escape(value):
    # A cell must not introduce a Quarto shortcode or close the raw HTML fence.
    return (escape(value).replace("{", "&#123;").replace("\n", "&#10;")
            .replace("\r", "&#13;").replace("`", "&#96;"))


def _cell(value, digits, ranks):
    number = NUMBER.fullmatch(value)
    attrs = f' class="numeric" data-rank="{ranks[Decimal(value)]}"' if number else ""
    shown = value
    if digits and number and any(c in value for c in ".eE"):
        shown = format(Decimal(value), f".{digits}g")
        attrs += f' data-value="{_escape(value)}"'
    return f"<td{attrs}>{_escape(shown)}</td>"


def _render(path, options):
    limit = int(options.get("limit", "200"))
    digits = int(options["digits"]) if "digits" in options else None
    order = options.get("order", "asc")
    download = options.get("download", "false")
    if not 1 <= limit <= 2000 or (digits is not None and not 1 <= digits <= 16):
        raise ValueError("Table limit must be 1–2000 and digits must be 1–16")
    if order not in {"asc", "desc"} or ("order" in options and "sort" not in options):
        raise ValueError("Use order=asc or order=desc with a sort column")
    if download not in {"true", "false"}:
        raise ValueError("Use download=true or download=false")

    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.reader(source, delimiter="\t" if path.suffix.lower() == ".tsv" else ",",
                            strict=True)
        header = next(reader, [])
        columns = options["columns"].split(",") if "columns" in options else header
        labels = options["labels"].split(",") if "labels" in options else columns
        if (not header or len(set(header)) != len(header) or not all(header)
                or len(labels) != len(columns) or not all(labels)
                or len(set(columns)) != len(columns) or not set(columns) <= set(header)):
            raise ValueError(f"Check unique headers, selected columns and matching labels in {path}")
        indices = [header.index(column) for column in columns]

        def rows():
            for row in reader:
                if not row:
                    continue
                if len(row) != len(header):
                    raise ValueError(f"Wrong column count in {path} at line {reader.line_num}")
                yield [row[index] for index in indices]

        if "sort" in options:
            if options["sort"] not in columns:
                raise ValueError(f"Sort column {options['sort']} is not selected in {path}")
            col = columns.index(options["sort"])
            descending = order == "desc"
            select = heapq.nlargest if descending else heapq.nsmallest
            selected = select(limit + 1, rows(), key=lambda row: _sort_key(row[col], descending))
        else:
            selected = list(islice(rows(), limit + 1))

    html = ['```{=html}', f'<div class="wiki-table" data-download="{download}">',
            '<div class="wiki-table-scroll" tabindex="0"><table data-quarto-disable-processing="true"><thead><tr>']
    direction = "ascending" if order == "asc" else "descending"
    for column, label in zip(columns, labels):
        sort = f' aria-sort="{direction}"' if column == options.get("sort") else ""
        html.append(f'<th scope="col"{sort}>{_escape(label)}</th>')
    html.append("</tr></thead><tbody>")
    # Preserve numeric ordering even for p-values below JavaScript's minimum float.
    shown = selected[:limit]
    ranks = []
    for values in zip(*shown):
        ordered = sorted({Decimal(v) for v in values if NUMBER.fullmatch(v)})
        ranks.append({value: rank for rank, value in enumerate(ordered)})
    for row in shown:
        cells = (_cell(value, digits, rank) for value, rank in zip(row, ranks))
        html.append("<tr>" + "".join(cells) + "</tr>")
    html.append("</tbody></table></div>")
    if len(selected) > limit:
        html.append(f'<p class="wiki-table-note">Only the first {limit} rows are included.</p>')
    if not selected:
        html.append('<p class="wiki-table-note">The source has no data rows.</p>')
    html.extend(["</div>", "```"])
    return "\n".join(html)


def expand_tables(text: str, report: Path) -> str:
    """Expand standalone table shortcodes in a staging copy of report source."""
    try:
        return SHORTCODE.sub(lambda match: _render(*_parse(match, report)), text)
    except csv.Error as exc:
        raise ValueError(f"Invalid CSV/TSV: {exc}") from exc

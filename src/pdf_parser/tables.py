from __future__ import annotations

import re
from collections.abc import Iterable
from typing import Any

from .models import ExtractedTable


def _normalise_key(value: object) -> str:
    return re.sub(r"[\s_-]+", "", str(value)).lower()


def _value(node: dict[str, Any], *names: str, default: Any = None) -> Any:
    wanted = {_normalise_key(name) for name in names}
    for key, value in node.items():
        if _normalise_key(key) in wanted:
            return value
    return default


def _node_type(node: dict[str, Any]) -> str:
    return _normalise_key(_value(node, "type", default=""))


def _children(node: dict[str, Any]) -> Iterable[Any]:
    for key in ("kids", "children", "content"):
        value = _value(node, key)
        if isinstance(value, (list, dict)):
            yield value


def _text_from_node(node: Any) -> str:
    parts: list[str] = []

    def visit(value: Any) -> None:
        if isinstance(value, str):
            cleaned = " ".join(value.split())
            if cleaned:
                parts.append(cleaned)
            return
        if isinstance(value, list):
            for item in value:
                visit(item)
            return
        if not isinstance(value, dict):
            return

        direct = _value(value, "content", "text", "value")
        if isinstance(direct, str):
            cleaned = " ".join(direct.split())
            if cleaned:
                parts.append(cleaned)

        for child in _children(value):
            visit(child)

    visit(node)
    return " ".join(dict.fromkeys(parts))


def _table_nodes(document: Any) -> list[dict[str, Any]]:
    found: list[dict[str, Any]] = []

    def visit(value: Any) -> None:
        if isinstance(value, list):
            for item in value:
                visit(item)
            return
        if not isinstance(value, dict):
            return

        kind = _node_type(value)
        if kind in {"table", "tabular"}:
            found.append(value)
            return

        for child in value.values():
            if isinstance(child, (dict, list)):
                visit(child)

    visit(document)
    return found


def _row_nodes(table: dict[str, Any]) -> list[dict[str, Any]]:
    rows = _value(table, "rows", "table rows")
    if isinstance(rows, list):
        return [row for row in rows if isinstance(row, dict)]

    result: list[dict[str, Any]] = []
    for child in _children(table):
        values = child if isinstance(child, list) else [child]
        result.extend(
            row for row in values if isinstance(row, dict) and _node_type(row) == "tablerow"
        )
    return result


def _cell_nodes(row: dict[str, Any]) -> list[dict[str, Any]]:
    cells = _value(row, "cells", "table cells")
    if isinstance(cells, list):
        return [cell for cell in cells if isinstance(cell, dict)]

    result: list[dict[str, Any]] = []
    for child in _children(row):
        values = child if isinstance(child, list) else [child]
        result.extend(
            cell
            for cell in values
            if isinstance(cell, dict) and _node_type(cell) in {"tablecell", "cell"}
        )
    return result


def _int_value(node: dict[str, Any], *names: str, default: int) -> int:
    value = _value(node, *names, default=default)
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _table_grid(table: dict[str, Any]) -> list[list[str]]:
    row_nodes = _row_nodes(table)
    declared_rows = _int_value(table, "number of rows", "row count", default=len(row_nodes))
    declared_cols = _int_value(table, "number of columns", "column count", default=0)

    cell_specs: list[tuple[int, int, int, int, str]] = []
    for fallback_row, row in enumerate(row_nodes, start=1):
        row_number = _int_value(row, "row number", "row", default=fallback_row)
        for fallback_col, cell in enumerate(_cell_nodes(row), start=1):
            cell_row = _int_value(cell, "row number", "row", default=row_number)
            cell_col = _int_value(cell, "column number", "column", default=fallback_col)
            row_span = max(_int_value(cell, "row span", "rowspan", default=1), 1)
            col_span = max(_int_value(cell, "column span", "colspan", default=1), 1)
            cell_specs.append((cell_row, cell_col, row_span, col_span, _text_from_node(cell)))
            declared_rows = max(declared_rows, cell_row + row_span - 1)
            declared_cols = max(declared_cols, cell_col + col_span - 1)

    if not cell_specs and row_nodes:
        plain_rows: list[list[str]] = []
        for row in row_nodes:
            cells = _cell_nodes(row)
            plain_rows.append([_text_from_node(cell) for cell in cells])
        return plain_rows

    if declared_rows <= 0 or declared_cols <= 0:
        return []

    grid = [["" for _ in range(declared_cols)] for _ in range(declared_rows)]
    for row, col, _row_span, _col_span, text in cell_specs:
        row_index = max(row - 1, 0)
        col_index = max(col - 1, 0)
        if row_index < declared_rows and col_index < declared_cols:
            grid[row_index][col_index] = text
    return grid


def extract_tables_from_json(document: Any, source: str = "OpenDataLoader") -> list[ExtractedTable]:
    tables: list[ExtractedTable] = []
    for index, node in enumerate(_table_nodes(document), start=1):
        rows = _table_grid(node)
        if not rows:
            continue
        page = _int_value(node, "page number", "page", default=0) or None
        bbox = _value(node, "bounding box", "bbox")
        if not (
            isinstance(bbox, list)
            and len(bbox) == 4
            and all(isinstance(value, (int, float)) for value in bbox)
        ):
            bbox = None
        tables.append(
            ExtractedTable(
                name=f"표 {index}",
                page=page,
                rows=rows,
                source=source,
                bounding_box=bbox,
            )
        )
    return tables


def _split_markdown_row(line: str) -> list[str]:
    stripped = line.strip()
    if stripped.startswith("|"):
        stripped = stripped[1:]
    if stripped.endswith("|") and not stripped.endswith(r"\|"):
        stripped = stripped[:-1]
    return [
        cell.replace(r"\|", "|").replace("<br>", "\n").strip()
        for cell in re.split(r"(?<!\\)\|", stripped)
    ]


def _is_separator_row(cells: list[str]) -> bool:
    return bool(cells) and all(re.fullmatch(r":?-{3,}:?", cell.strip()) for cell in cells)


def extract_tables_from_markdown(markdown: str, source: str = "pdf-inspector") -> list[ExtractedTable]:
    lines = markdown.splitlines()
    tables: list[ExtractedTable] = []
    index = 0
    while index + 1 < len(lines):
        header = _split_markdown_row(lines[index]) if "|" in lines[index] else []
        separator = _split_markdown_row(lines[index + 1]) if "|" in lines[index + 1] else []
        if not header or not _is_separator_row(separator) or len(header) != len(separator):
            index += 1
            continue

        rows = [header]
        cursor = index + 2
        while cursor < len(lines) and "|" in lines[cursor] and lines[cursor].strip():
            row = _split_markdown_row(lines[cursor])
            if len(row) < len(header):
                row.extend([""] * (len(header) - len(row)))
            rows.append(row[: len(header)])
            cursor += 1

        tables.append(
            ExtractedTable(
                name=f"표 {len(tables) + 1}",
                page=None,
                rows=rows,
                source=source,
            )
        )
        index = cursor
    return tables

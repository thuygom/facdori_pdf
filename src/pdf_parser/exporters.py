from __future__ import annotations

import io
import json
import re
import zipfile
from dataclasses import asdict

import pandas as pd

from .models import ExtractedTable, ParseResult


def table_to_dataframe(
    table: ExtractedTable, use_first_row_as_header: bool = True
) -> pd.DataFrame:
    width = table.column_count
    rows = [row + [""] * (width - len(row)) for row in table.rows]
    if not rows:
        return pd.DataFrame()

    if use_first_row_as_header and len(rows) > 1:
        candidate = [cell.strip() or f"열 {index}" for index, cell in enumerate(rows[0], start=1)]
        seen: dict[str, int] = {}
        headers: list[str] = []
        for value in candidate:
            seen[value] = seen.get(value, 0) + 1
            headers.append(value if seen[value] == 1 else f"{value}_{seen[value]}")
        return pd.DataFrame(rows[1:], columns=headers)

    return pd.DataFrame(rows, columns=[f"열 {index}" for index in range(1, width + 1)])


def _sheet_name(name: str, index: int) -> str:
    cleaned = re.sub(r"[\[\]:*?/\\]", "_", name).strip() or f"표_{index}"
    return cleaned[:31]


def tables_to_excel(tables: list[ExtractedTable], use_first_row_as_header: bool = True) -> bytes:
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        for index, table in enumerate(tables, start=1):
            frame = table_to_dataframe(table, use_first_row_as_header)
            frame.to_excel(writer, sheet_name=_sheet_name(table.name, index), index=False)
    return buffer.getvalue()


def result_metadata(result: ParseResult) -> dict[str, object]:
    return {
        "filename": result.filename,
        "engine_used": result.engine_used,
        "elapsed_seconds": round(result.elapsed_seconds, 4),
        "routing_reason": result.routing_reason,
        "warnings": result.warnings,
        "inspection": asdict(result.inspection) if result.inspection else None,
        "tables": [
            {
                "name": table.name,
                "page": table.page,
                "row_count": table.row_count,
                "column_count": table.column_count,
                "source": table.source,
                "bounding_box": table.bounding_box,
            }
            for table in result.tables
        ],
    }


def result_bundle(result: ParseResult, use_first_row_as_header: bool = True) -> bytes:
    buffer = io.BytesIO()
    stem = re.sub(r"[^\w가-힣.-]+", "_", result.filename.rsplit(".", 1)[0]).strip("_") or "result"
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(f"{stem}.md", result.markdown.encode("utf-8-sig"))
        archive.writestr(
            f"{stem}_metadata.json",
            json.dumps(result_metadata(result), ensure_ascii=False, indent=2).encode("utf-8"),
        )
        if result.raw_json is not None:
            archive.writestr(
                f"{stem}_opendataloader.json",
                json.dumps(result.raw_json, ensure_ascii=False, indent=2).encode("utf-8"),
            )
        for index, table in enumerate(result.tables, start=1):
            frame = table_to_dataframe(table, use_first_row_as_header)
            archive.writestr(
                f"tables/{index:02d}_{table.name}.csv",
                frame.to_csv(index=False).encode("utf-8-sig"),
            )
        if result.tables:
            archive.writestr(
                f"{stem}_tables.xlsx",
                tables_to_excel(result.tables, use_first_row_as_header),
            )
    return buffer.getvalue()

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class InspectionResult:
    pdf_type: str = "unknown"
    confidence: float = 0.0
    page_count: int = 0
    processing_time_ms: int = 0
    pages_needing_ocr: list[int] = field(default_factory=list)
    pages_with_tables: list[int] = field(default_factory=list)
    pages_with_columns: list[int] = field(default_factory=list)
    is_complex_layout: bool = False
    has_encoding_issues: bool = False
    title: str | None = None


@dataclass(slots=True)
class ExtractedTable:
    name: str
    page: int | None
    rows: list[list[str]]
    source: str
    bounding_box: list[float] | None = None

    @property
    def row_count(self) -> int:
        return len(self.rows)

    @property
    def column_count(self) -> int:
        return max((len(row) for row in self.rows), default=0)


@dataclass(slots=True)
class ParseOptions:
    engine: str = "auto"
    table_method: str = "cluster"
    threads: int = 4
    use_struct_tree: bool = False
    hybrid_enabled: bool = False
    hybrid_url: str = "http://localhost:5002"
    hybrid_timeout_ms: int = 120_000
    keep_line_breaks: bool = False


@dataclass(slots=True)
class ParseResult:
    filename: str
    engine_used: str
    elapsed_seconds: float
    markdown: str
    tables: list[ExtractedTable] = field(default_factory=list)
    inspection: InspectionResult | None = None
    raw_json: dict[str, Any] | list[Any] | None = None
    warnings: list[str] = field(default_factory=list)
    routing_reason: str = ""

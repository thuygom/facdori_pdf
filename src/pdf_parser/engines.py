from __future__ import annotations

import importlib.util
import json
import tempfile
import time
from pathlib import Path
from typing import Any

from .models import InspectionResult, ParseOptions, ParseResult
from .tables import extract_tables_from_json, extract_tables_from_markdown


def _list_attr(value: Any, name: str) -> list[int]:
    data = getattr(value, name, None)
    return list(data) if data is not None else []


class PdfInspectorEngine:
    display_name = "pdf-inspector"

    @staticmethod
    def available() -> bool:
        return importlib.util.find_spec("pdf_inspector") is not None

    def parse(self, pdf_path: Path) -> ParseResult:
        if not self.available():
            raise RuntimeError("pdf-inspector가 설치되어 있지 않습니다. uv sync를 먼저 실행해 주세요.")

        import pdf_inspector

        started = time.perf_counter()
        result = pdf_inspector.process_pdf(str(pdf_path))
        markdown = getattr(result, "markdown", None) or ""
        inspection = InspectionResult(
            pdf_type=str(getattr(result, "pdf_type", "unknown")),
            confidence=float(getattr(result, "confidence", 0.0) or 0.0),
            page_count=int(getattr(result, "page_count", 0) or 0),
            processing_time_ms=int(getattr(result, "processing_time_ms", 0) or 0),
            pages_needing_ocr=_list_attr(result, "pages_needing_ocr"),
            pages_with_tables=_list_attr(result, "pages_with_tables"),
            pages_with_columns=_list_attr(result, "pages_with_columns"),
            is_complex_layout=bool(getattr(result, "is_complex_layout", False)),
            has_encoding_issues=bool(getattr(result, "has_encoding_issues", False)),
            title=getattr(result, "title", None),
        )
        warnings: list[str] = []
        if inspection.pages_needing_ocr:
            warnings.append(
                "선택 가능한 텍스트가 없는 페이지가 있습니다. 한국어 스캔 문서는 Hybrid OCR을 켜는 것이 좋습니다."
            )
        if inspection.has_encoding_issues:
            warnings.append("PDF 글꼴 인코딩 문제가 감지되어 일부 글자가 깨질 수 있습니다.")

        return ParseResult(
            filename=pdf_path.name,
            engine_used=self.display_name,
            elapsed_seconds=time.perf_counter() - started,
            markdown=markdown,
            tables=extract_tables_from_markdown(markdown),
            inspection=inspection,
            warnings=warnings,
        )


class OpenDataLoaderEngine:
    display_name = "OpenDataLoader"

    @staticmethod
    def available() -> bool:
        return importlib.util.find_spec("opendataloader_pdf") is not None

    @staticmethod
    def _read_artifact(output_dir: Path, suffixes: tuple[str, ...]) -> tuple[Path | None, str]:
        candidates = sorted(
            (
                path
                for path in output_dir.rglob("*")
                if path.is_file() and path.suffix.lower() in suffixes
            ),
            key=lambda path: path.stat().st_mtime_ns,
            reverse=True,
        )
        if not candidates:
            return None, ""
        selected = candidates[0]
        return selected, selected.read_text(encoding="utf-8-sig", errors="replace")

    def parse(self, pdf_path: Path, options: ParseOptions) -> ParseResult:
        if not self.available():
            raise RuntimeError(
                "OpenDataLoader PDF가 설치되어 있지 않습니다. uv sync를 먼저 실행해 주세요."
            )

        import opendataloader_pdf

        started = time.perf_counter()
        kwargs: dict[str, Any] = {
            "input_path": str(pdf_path),
            "format": "json,markdown",
            "quiet": True,
            "table_method": options.table_method,
            "threads": str(max(options.threads, 1)),
            "image_output": "off",
            "keep_line_breaks": options.keep_line_breaks,
            "use_struct_tree": options.use_struct_tree,
        }
        if options.hybrid_enabled:
            kwargs.update(
                {
                    "hybrid": "docling-fast",
                    "hybrid_url": options.hybrid_url,
                    "hybrid_timeout": str(options.hybrid_timeout_ms),
                    "hybrid_fallback": True,
                }
            )

        with tempfile.TemporaryDirectory(prefix="facdori-odl-") as temporary_dir:
            output_dir = Path(temporary_dir)
            kwargs["output_dir"] = str(output_dir)
            opendataloader_pdf.convert(**kwargs)

            json_path, json_text = self._read_artifact(output_dir, (".json",))
            markdown_path, markdown = self._read_artifact(output_dir, (".md", ".markdown"))
            if json_path is None:
                raise RuntimeError("OpenDataLoader가 JSON 결과 파일을 만들지 못했습니다.")

            try:
                raw_json = json.loads(json_text)
            except json.JSONDecodeError as error:
                raise RuntimeError(f"OpenDataLoader JSON 결과를 읽을 수 없습니다: {error}") from error

            tables = extract_tables_from_json(raw_json)
            if not tables and markdown:
                tables = extract_tables_from_markdown(markdown, source=self.display_name)

            warnings: list[str] = []
            if not markdown_path:
                warnings.append("Markdown 결과 파일이 없어 JSON과 표 결과만 표시합니다.")

        return ParseResult(
            filename=pdf_path.name,
            engine_used=self.display_name + (" Hybrid" if options.hybrid_enabled else ""),
            elapsed_seconds=time.perf_counter() - started,
            markdown=markdown,
            tables=tables,
            raw_json=raw_json,
            warnings=warnings,
        )

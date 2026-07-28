from __future__ import annotations

import time
from pathlib import Path

from .engines import OpenDataLoaderEngine, PdfInspectorEngine
from .models import ParseOptions, ParseResult


class PdfParsingPipeline:
    def __init__(self) -> None:
        self.inspector = PdfInspectorEngine()
        self.opendataloader = OpenDataLoaderEngine()

    @staticmethod
    def _routing_reasons(result: ParseResult) -> list[str]:
        inspection = result.inspection
        if inspection is None:
            return ["검사 결과 없음"]

        reasons: list[str] = []
        if inspection.pdf_type not in {"text_based", "textbased"}:
            reasons.append(f"문서 유형: {inspection.pdf_type}")
        if inspection.pages_with_tables:
            reasons.append("표가 있는 페이지 감지")
        if inspection.pages_with_columns:
            reasons.append("다단 레이아웃 감지")
        if inspection.is_complex_layout:
            reasons.append("복합 레이아웃 감지")
        if inspection.has_encoding_issues:
            reasons.append("글꼴 인코딩 문제")
        if not result.markdown.strip():
            reasons.append("빠른 추출 결과 없음")
        return reasons

    def parse(self, pdf_path: str | Path, options: ParseOptions | None = None) -> ParseResult:
        path = Path(pdf_path)
        if not path.is_file():
            raise FileNotFoundError(f"PDF 파일을 찾을 수 없습니다: {path}")
        if path.suffix.lower() != ".pdf":
            raise ValueError("PDF 파일만 처리할 수 있습니다.")

        options = options or ParseOptions()
        if options.engine == "pdf-inspector":
            return self.inspector.parse(path)
        if options.engine == "opendataloader":
            return self.opendataloader.parse(path, options)
        if options.engine != "auto":
            raise ValueError(f"지원하지 않는 엔진입니다: {options.engine}")

        started = time.perf_counter()
        fast_result = self.inspector.parse(path)
        reasons = self._routing_reasons(fast_result)
        if not reasons:
            fast_result.routing_reason = "단순 텍스트 PDF라 빠른 경로를 사용했습니다."
            return fast_result

        try:
            structured = self.opendataloader.parse(path, options)
        except Exception as error:
            fast_result.elapsed_seconds = time.perf_counter() - started
            fast_result.routing_reason = " · ".join(reasons)
            fast_result.warnings.append(
                f"구조화 추출에 실패해 pdf-inspector 결과로 대체했습니다: {error}"
            )
            return fast_result

        structured.elapsed_seconds = time.perf_counter() - started
        structured.inspection = fast_result.inspection
        structured.engine_used = f"{fast_result.engine_used} → {structured.engine_used}"
        structured.routing_reason = " · ".join(reasons)
        structured.warnings = [*fast_result.warnings, *structured.warnings]
        if not structured.tables and fast_result.tables:
            structured.tables = fast_result.tables
            structured.warnings.append(
                "OpenDataLoader 구조 결과에는 표가 없어 pdf-inspector가 감지한 Markdown 표를 사용했습니다."
            )
        return structured

from pdf_parser.models import ExtractedTable, InspectionResult, ParseResult
from pdf_parser.pipeline import PdfParsingPipeline


def _result(**inspection_values: object) -> ParseResult:
    return ParseResult(
        filename="sample.pdf",
        engine_used="pdf-inspector",
        elapsed_seconds=0.01,
        markdown="내용",
        inspection=InspectionResult(**inspection_values),
    )


def test_simple_text_pdf_stays_on_fast_path() -> None:
    result = _result(pdf_type="text_based", confidence=0.99)
    assert PdfParsingPipeline._routing_reasons(result) == []


def test_table_pdf_routes_to_structured_parser() -> None:
    result = _result(
        pdf_type="text_based",
        confidence=0.99,
        pages_with_tables=[2],
        is_complex_layout=True,
    )
    reasons = PdfParsingPipeline._routing_reasons(result)
    assert "표가 있는 페이지 감지" in reasons
    assert "복합 레이아웃 감지" in reasons


def test_auto_pipeline_keeps_fast_tables_when_structured_parser_misses_them(
    tmp_path, monkeypatch
) -> None:
    pdf_path = tmp_path / "sample.pdf"
    pdf_path.write_bytes(b"%PDF-1.4")
    fast = _result(
        pdf_type="text_based",
        pages_with_tables=[1],
        is_complex_layout=True,
    )
    fast.tables = [
        ExtractedTable(
            name="표 1",
            page=1,
            rows=[["항목", "값"], ["가", "1"]],
            source="pdf-inspector",
        )
    ]
    structured = ParseResult(
        filename="sample.pdf",
        engine_used="OpenDataLoader",
        elapsed_seconds=0.2,
        markdown="내용",
    )
    pipeline = PdfParsingPipeline()
    monkeypatch.setattr(pipeline.inspector, "parse", lambda _path: fast)
    monkeypatch.setattr(pipeline.opendataloader, "parse", lambda _path, _options: structured)

    result = pipeline.parse(pdf_path)

    assert len(result.tables) == 1
    assert result.tables[0].source == "pdf-inspector"

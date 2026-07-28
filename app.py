from __future__ import annotations

import html
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

import streamlit as st


ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from pdf_parser.engines import OpenDataLoaderEngine, PdfInspectorEngine
from pdf_parser.exporters import result_bundle, table_to_dataframe, tables_to_excel
from pdf_parser.models import ParseOptions, ParseResult
from pdf_parser.pipeline import PdfParsingPipeline


st.set_page_config(
    page_title="PDF 구조 추출기",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
      .stApp { background:
        radial-gradient(circle at 15% 0%, rgba(37,99,235,.08), transparent 28rem),
        #f6f8fc;
      }
      .block-container { max-width: 1320px; padding-top: 2.25rem; }
      h1, h2, h3 { letter-spacing: -.035em; }
      [data-testid="stMetric"] {
        background: white; border: 1px solid #e7eaf0; border-radius: 16px;
        padding: 1rem 1.1rem; box-shadow: 0 8px 28px rgba(23,32,51,.04);
      }
      [data-testid="stFileUploader"] {
        background: rgba(255,255,255,.86); border-radius: 18px; padding: .65rem;
      }
      .hero-kicker { color:#2563eb; font-weight:750; font-size:.82rem;
        letter-spacing:.08em; text-transform:uppercase; margin-bottom:.4rem; }
      .hero-copy { color:#596579; max-width:760px; font-size:1.04rem; line-height:1.65; }
      .status-pill { display:inline-flex; align-items:center; gap:.35rem; padding:.34rem .62rem;
        border:1px solid #e4e7ed; border-radius:999px; background:white; color:#4a5568;
        font-size:.78rem; margin:.12rem .15rem .12rem 0; }
      .status-dot-ok { color:#16a34a; } .status-dot-bad { color:#dc2626; }
      .route-box { border-left:3px solid #2563eb; background:#eff6ff; color:#334155;
        padding:.8rem 1rem; border-radius:0 12px 12px 0; margin:.4rem 0 1rem; }
    </style>
    """,
    unsafe_allow_html=True,
)


TYPE_LABELS = {
    "text_based": "텍스트 PDF",
    "textbased": "텍스트 PDF",
    "scanned": "스캔 PDF",
    "image_based": "이미지 PDF",
    "imagebased": "이미지 PDF",
    "mixed": "혼합 PDF",
    "unknown": "알 수 없음",
}


def _engine_status_html() -> str:
    checks = [
        ("pdf-inspector", PdfInspectorEngine.available()),
        ("OpenDataLoader", OpenDataLoaderEngine.available()),
        ("Java", shutil.which("java") is not None),
    ]
    return "".join(
        (
            '<span class="status-pill">'
            f'<span class="{"status-dot-ok" if ready else "status-dot-bad"}">●</span>'
            f"{html.escape(name)} {'준비됨' if ready else '필요'}</span>"
        )
        for name, ready in checks
    )


def _sample_pdfs() -> list[Path]:
    return sorted((ROOT / "pdf").glob("*.pdf")) if (ROOT / "pdf").is_dir() else []


def _write_upload(uploaded_file: object, directory: Path) -> Path:
    filename = Path(getattr(uploaded_file, "name", "upload.pdf")).name
    if not filename.lower().endswith(".pdf"):
        filename += ".pdf"
    path = directory / filename
    path.write_bytes(getattr(uploaded_file, "getvalue")())
    return path


def _parse_source(source_path: Path, options: ParseOptions) -> ParseResult:
    return PdfParsingPipeline().parse(source_path, options)


def _render_result(result: ParseResult) -> None:
    inspection = result.inspection
    pages = inspection.page_count if inspection else (
        int(result.raw_json.get("number of pages", 0))
        if isinstance(result.raw_json, dict)
        else 0
    )
    pdf_type = TYPE_LABELS.get(inspection.pdf_type, inspection.pdf_type) if inspection else "구조 분석"

    st.subheader("추출 결과")
    metrics = st.columns(4)
    metrics[0].metric("처리 시간", f"{result.elapsed_seconds:.2f}초")
    metrics[1].metric("페이지", f"{pages:,}" if pages else "-")
    metrics[2].metric("문서 유형", pdf_type)
    metrics[3].metric("추출된 표", f"{len(result.tables):,}개")

    st.caption(f"사용 엔진: {result.engine_used}")
    if result.routing_reason:
        st.markdown(
            f'<div class="route-box"><b>자동 라우팅</b><br>{html.escape(result.routing_reason)}</div>',
            unsafe_allow_html=True,
        )
    for warning in dict.fromkeys(result.warnings):
        st.warning(warning)

    first_row_header = st.toggle(
        "표의 첫 행을 열 이름으로 사용",
        value=True,
        help="CSV와 Excel 다운로드에도 동일하게 적용됩니다.",
    )
    downloads = st.columns([1, 1, 2])
    downloads[0].download_button(
        "결과 전체 ZIP",
        data=result_bundle(result, first_row_header),
        file_name=f"{Path(result.filename).stem}_parsed.zip",
        mime="application/zip",
        width="stretch",
    )
    if result.tables:
        downloads[1].download_button(
            "모든 표 Excel",
            data=tables_to_excel(result.tables, first_row_header),
            file_name=f"{Path(result.filename).stem}_tables.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            width="stretch",
        )

    table_tab, markdown_tab, json_tab, detail_tab = st.tabs(
        ["표", "Markdown", "구조화 JSON", "진단"]
    )
    with table_tab:
        if not result.tables:
            st.info("감지된 표가 없습니다. 복잡한 표라면 Hybrid 모드를 켜서 다시 시도해 보세요.")
        for index, table in enumerate(result.tables, start=1):
            page_label = f" · {table.page}페이지" if table.page else ""
            with st.expander(
                f"{table.name}{page_label} · {table.row_count}행 × {table.column_count}열",
                expanded=index == 1,
            ):
                frame = table_to_dataframe(table, first_row_header)
                st.dataframe(frame, width="stretch", hide_index=True)
                st.caption(f"추출 엔진: {table.source}")
                st.download_button(
                    "CSV 내려받기",
                    data=frame.to_csv(index=False).encode("utf-8-sig"),
                    file_name=f"{Path(result.filename).stem}_table_{index:02d}.csv",
                    mime="text/csv",
                    key=f"csv-{index}",
                )

    with markdown_tab:
        if result.markdown:
            preview, raw = st.tabs(["미리보기", "원문"])
            with preview:
                st.markdown(result.markdown)
            with raw:
                st.code(result.markdown, language="markdown", line_numbers=True)
            st.download_button(
                "Markdown 내려받기",
                data=result.markdown.encode("utf-8-sig"),
                file_name=f"{Path(result.filename).stem}.md",
                mime="text/markdown",
            )
        else:
            st.info("Markdown 결과가 없습니다.")

    with json_tab:
        if result.raw_json is not None:
            st.json(result.raw_json, expanded=1)
            st.download_button(
                "JSON 내려받기",
                data=json.dumps(result.raw_json, ensure_ascii=False, indent=2).encode("utf-8"),
                file_name=f"{Path(result.filename).stem}.json",
                mime="application/json",
            )
        else:
            st.info("빠른 경로는 구조화 JSON을 만들지 않습니다. OpenDataLoader 모드로 다시 실행하세요.")

    with detail_tab:
        if inspection:
            cols = st.columns(2)
            cols[0].write(
                {
                    "신뢰도": round(inspection.confidence, 3),
                    "복합 레이아웃": inspection.is_complex_layout,
                    "글꼴 인코딩 문제": inspection.has_encoding_issues,
                }
            )
            cols[1].write(
                {
                    "OCR 필요 페이지": inspection.pages_needing_ocr or "없음",
                    "표 감지 페이지": inspection.pages_with_tables or "없음",
                    "다단 페이지": inspection.pages_with_columns or "없음",
                }
            )
        else:
            st.info("이 실행에서는 pdf-inspector 진단을 수행하지 않았습니다.")


st.markdown('<div class="hero-kicker">LOCAL · PRIVATE · KOREAN READY</div>', unsafe_allow_html=True)
st.title("PDF 구조 추출기")
st.markdown(
    """
    <div class="hero-copy">
      PDF를 먼저 빠르게 판별한 뒤, 필요한 문서만 구조 분석으로 넘깁니다.
      한국어 텍스트와 표를 Markdown·JSON·CSV·Excel로 한 번에 확인할 수 있습니다.
    </div>
    """,
    unsafe_allow_html=True,
)
st.markdown(_engine_status_html(), unsafe_allow_html=True)

with st.sidebar:
    st.header("분석 설정")
    engine_label = st.radio(
        "처리 방식",
        ["자동 (권장)", "초고속", "구조 우선"],
        help=(
            "자동은 pdf-inspector로 먼저 검사한 뒤 표·다단·스캔 문서만 "
            "OpenDataLoader로 넘깁니다."
        ),
    )
    engine_map = {
        "자동 (권장)": "auto",
        "초고속": "pdf-inspector",
        "구조 우선": "opendataloader",
    }
    table_method = st.selectbox(
        "표 감지 방식",
        ["cluster", "default"],
        format_func=lambda value: "선 + 정렬 군집 (권장)" if value == "cluster" else "테두리 선 중심",
    )
    max_threads = max(1, min(os.cpu_count() or 4, 16))
    threads = st.slider("처리 스레드", 1, max_threads, min(4, max_threads))
    keep_line_breaks = st.toggle("원본 줄바꿈 유지", value=False)
    use_struct_tree = st.toggle(
        "PDF 태그 구조 우선",
        value=False,
        help="접근성 태그가 잘 만들어진 PDF에서만 권장합니다. Hybrid보다 우선 적용됩니다.",
    )

    st.divider()
    st.subheader("한국어 스캔/OCR")
    hybrid_enabled = st.toggle(
        "Hybrid 백엔드 사용",
        value=False,
        help="복잡한 표 또는 스캔 문서용입니다. localhost:5002 백엔드가 필요합니다.",
    )
    default_hybrid_url = os.getenv("ODL_HYBRID_URL", "http://localhost:5002")
    hybrid_url = st.text_input(
        "Hybrid 주소",
        value=default_hybrid_url,
        disabled=not hybrid_enabled,
    )
    if hybrid_enabled:
        st.caption("한국어 스캔 PDF는 백엔드를 `--force-ocr --ocr-lang \"ko,en\"`로 실행하세요.")
    if use_struct_tree and hybrid_enabled:
        st.warning("태그 구조가 있는 PDF에서는 태그 구조가 Hybrid보다 우선합니다.")

    st.divider()
    st.caption("문서는 기본 설정에서 외부 서버로 전송되지 않고 이 PC 안에서 처리됩니다.")

uploaded = st.file_uploader(
    "분석할 PDF를 놓아주세요",
    type=["pdf"],
    accept_multiple_files=False,
    help="최대 500MB",
)

samples = _sample_pdfs()
sample_names = ["선택 안 함", *[path.name for path in samples]]
selected_sample = st.selectbox(
    "또는 작업 폴더의 샘플 PDF로 테스트",
    sample_names,
    disabled=uploaded is not None,
)

source_ready = uploaded is not None or selected_sample != "선택 안 함"
parse_clicked = st.button(
    "PDF 분석 시작",
    type="primary",
    width="stretch",
    disabled=not source_ready,
)

if parse_clicked:
    options = ParseOptions(
        engine=engine_map[engine_label],
        table_method=table_method,
        threads=threads,
        use_struct_tree=use_struct_tree,
        hybrid_enabled=hybrid_enabled,
        hybrid_url=hybrid_url.strip() or default_hybrid_url,
        keep_line_breaks=keep_line_breaks,
    )
    try:
        with st.status("PDF를 분석하고 있습니다...", expanded=True) as status:
            if uploaded is not None:
                with tempfile.TemporaryDirectory(prefix="facdori-upload-") as directory:
                    source = _write_upload(uploaded, Path(directory))
                    st.write("업로드 파일을 안전한 임시 공간에서 처리 중입니다.")
                    result = _parse_source(source, options)
            else:
                source = next(path for path in samples if path.name == selected_sample)
                st.write(f"샘플 문서 분석 중: {source.name}")
                result = _parse_source(source, options)
            status.update(label="분석이 끝났습니다.", state="complete", expanded=False)
        st.session_state["parse_result"] = result
    except Exception as error:
        st.session_state.pop("parse_result", None)
        st.error(f"분석 중 오류가 발생했습니다: {error}")
        st.exception(error)

if "parse_result" in st.session_state:
    st.divider()
    _render_result(st.session_state["parse_result"])
else:
    st.info("위에서 PDF를 업로드하거나 샘플을 고른 뒤 분석을 시작하세요.")

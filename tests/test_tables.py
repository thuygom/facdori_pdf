from pdf_parser.tables import extract_tables_from_json, extract_tables_from_markdown


def test_extracts_korean_markdown_table() -> None:
    markdown = """
본문입니다.

| 항목 | 2025년 | 2026년 |
|:---|---:|---:|
| 매출 | 120 | 180 |
| 영업이익 | 30 | 52 |
"""

    tables = extract_tables_from_markdown(markdown)

    assert len(tables) == 1
    assert tables[0].rows[0] == ["항목", "2025년", "2026년"]
    assert tables[0].rows[2] == ["영업이익", "30", "52"]


def test_extracts_opendataloader_table_with_spans() -> None:
    document = {
        "file name": "한국어.pdf",
        "number of pages": 1,
        "kids": [
            {
                "type": "table",
                "page number": 1,
                "bounding box": [10.0, 20.0, 500.0, 300.0],
                "number of rows": 2,
                "number of columns": 3,
                "rows": [
                    {
                        "type": "table row",
                        "row number": 1,
                        "cells": [
                            {
                                "row number": 1,
                                "column number": 1,
                                "row span": 1,
                                "column span": 2,
                                "kids": [{"type": "paragraph", "content": "분류"}],
                            },
                            {
                                "row number": 1,
                                "column number": 3,
                                "row span": 1,
                                "column span": 1,
                                "kids": [{"type": "paragraph", "content": "합계"}],
                            },
                        ],
                    },
                    {
                        "type": "table row",
                        "row number": 2,
                        "cells": [
                            {
                                "row number": 2,
                                "column number": 1,
                                "row span": 1,
                                "column span": 1,
                                "kids": [{"type": "paragraph", "content": "가"}],
                            },
                            {
                                "row number": 2,
                                "column number": 2,
                                "row span": 1,
                                "column span": 1,
                                "kids": [{"type": "paragraph", "content": "나"}],
                            },
                            {
                                "row number": 2,
                                "column number": 3,
                                "row span": 1,
                                "column span": 1,
                                "kids": [{"type": "paragraph", "content": "2"}],
                            },
                        ],
                    },
                ],
            }
        ],
    }

    tables = extract_tables_from_json(document)

    assert len(tables) == 1
    assert tables[0].page == 1
    assert tables[0].rows == [["분류", "", "합계"], ["가", "나", "2"]]
    assert tables[0].bounding_box == [10.0, 20.0, 500.0, 300.0]

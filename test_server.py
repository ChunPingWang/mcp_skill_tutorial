#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#     "mcp>=1.0.0",
#     "python-docx>=1.1.0",
# ]
# ///
"""mcp4word 測試程式

驗證項目：
1. list_templates() 能列出 templates/ 下的 .docx
2. fill_template() 能正確替換 %name% / %mobile% / %email%
3. 自訂 output_name 可正常運作
4. template 不存在時會丟出 FileNotFoundError
5. 替換結果不會殘留任何 % 佔位符
"""
from __future__ import annotations

import sys
import traceback
from pathlib import Path

from docx import Document

from server import OUTPUT_DIR, TEMPLATES_DIR, fill_template, list_templates

PLACEHOLDERS = ("%name%", "%mobile%", "%email%")


def _all_text(doc: Document) -> str:
    parts: list[str] = [p.text for p in doc.paragraphs]
    for t in doc.tables:
        for r in t.rows:
            for c in r.cells:
                parts.append(c.text)
    return "\n".join(parts)


def test_list_templates() -> None:
    names = list_templates()
    assert isinstance(names, list), "list_templates 應回傳 list"
    assert "Template for MCP Demo.docx" in names, f"缺少預設範本，實際: {names}"


def test_fill_template_default() -> None:
    out = fill_template(
        name="Rex Wang",
        mobile="0912-345-678",
        email="rex@example.com",
    )
    out_path = Path(out)
    assert out_path.exists(), f"輸出檔案不存在: {out_path}"
    assert out_path.parent == OUTPUT_DIR, "輸出目錄錯誤"

    text = _all_text(Document(str(out_path)))
    assert "Rex Wang" in text, "name 未替換"
    assert "0912-345-678" in text, "mobile 未替換"
    assert "rex@example.com" in text, "email 未替換"
    for ph in PLACEHOLDERS:
        assert ph not in text, f"殘留佔位符 {ph}"


def test_fill_template_custom_output_name() -> None:
    out = fill_template(
        name="Alice",
        mobile="0900-000-000",
        email="alice@example.com",
        output_name="alice-card",
    )
    out_path = Path(out)
    assert out_path.name == "alice-card.docx", f"output_name 未自動補 .docx: {out_path.name}"
    assert out_path.exists()

    text = _all_text(Document(str(out_path)))
    assert "Alice" in text and "alice@example.com" in text


def test_template_not_found() -> None:
    try:
        fill_template(
            name="X",
            mobile="X",
            email="X",
            template="not-exist.docx",
        )
    except FileNotFoundError:
        return
    raise AssertionError("應該丟出 FileNotFoundError")


def test_templates_dir_exists() -> None:
    assert TEMPLATES_DIR.exists(), "templates/ 目錄不存在"


TESTS = [
    test_templates_dir_exists,
    test_list_templates,
    test_fill_template_default,
    test_fill_template_custom_output_name,
    test_template_not_found,
]


def main() -> int:
    passed = 0
    failed = 0
    results: list[tuple[str, str, str]] = []  # (name, status, detail)
    for fn in TESTS:
        name = fn.__name__
        try:
            fn()
        except Exception as e:  # noqa: BLE001
            failed += 1
            results.append((name, "FAIL", f"{type(e).__name__}: {e}"))
            print(f"[FAIL] {name}: {e}")
            traceback.print_exc()
        else:
            passed += 1
            results.append((name, "PASS", ""))
            print(f"[PASS] {name}")

    total = passed + failed
    print(f"\n{passed}/{total} passed")

    # 把結果寫到 .last_test_results.md 供 README 引用
    summary = Path(__file__).parent / ".last_test_results.md"
    lines = ["| # | 測試項目 | 結果 | 備註 |", "|---|---|---|---|"]
    for i, (n, s, d) in enumerate(results, 1):
        icon = "✅" if s == "PASS" else "❌"
        lines.append(f"| {i} | `{n}` | {icon} {s} | {d or '-'} |")
    lines.append("")
    lines.append(f"**總計：{passed}/{total} 通過**")
    summary.write_text("\n".join(lines), encoding="utf-8")

    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())

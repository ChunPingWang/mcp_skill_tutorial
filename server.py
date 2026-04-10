#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#     "mcp>=1.0.0",
#     "python-docx>=1.1.0",
# ]
# ///
"""MCP server that fills Word templates under ./templates by replacing
%name%, %mobile%, %email% placeholders.
"""
from __future__ import annotations

import os
from pathlib import Path

from docx import Document
from mcp.server.fastmcp import FastMCP

ROOT = Path(__file__).resolve().parent
TEMPLATES_DIR = ROOT / "templates"
OUTPUT_DIR = ROOT / "output"

mcp = FastMCP("mcp4word")


def _replace_in_paragraph(paragraph, mapping: dict[str, str]) -> None:
    # Replace across runs by rewriting the full paragraph text when needed.
    full = "".join(run.text for run in paragraph.runs)
    if not any(k in full for k in mapping):
        return
    new = full
    for k, v in mapping.items():
        new = new.replace(k, v)
    if not paragraph.runs:
        paragraph.add_run(new)
        return
    paragraph.runs[0].text = new
    for run in paragraph.runs[1:]:
        run.text = ""


def _replace_everywhere(doc: Document, mapping: dict[str, str]) -> None:
    for p in doc.paragraphs:
        _replace_in_paragraph(p, mapping)
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    _replace_in_paragraph(p, mapping)
    for section in doc.sections:
        for hf in (section.header, section.footer):
            for p in hf.paragraphs:
                _replace_in_paragraph(p, mapping)


@mcp.tool()
def list_templates() -> list[str]:
    """List available .docx templates under the templates/ directory."""
    if not TEMPLATES_DIR.exists():
        return []
    return sorted(p.name for p in TEMPLATES_DIR.glob("*.docx"))


@mcp.tool()
def fill_template(
    name: str,
    mobile: str,
    email: str,
    template: str = "Template for MCP Demo.docx",
    output_name: str | None = None,
) -> str:
    """Fill a Word template by replacing %name%, %mobile%, %email%.

    Args:
        name: value to substitute for %name%
        mobile: value to substitute for %mobile%
        email: value to substitute for %email%
        template: template filename inside templates/ (default: the demo template)
        output_name: optional output filename; defaults to "<template-stem>-<name>.docx"

    Returns:
        Absolute path to the generated .docx file.
    """
    template_path = TEMPLATES_DIR / template
    if not template_path.exists():
        raise FileNotFoundError(f"Template not found: {template_path}")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    if not output_name:
        safe = "".join(c if c.isalnum() or c in "-_" else "_" for c in name) or "filled"
        output_name = f"{template_path.stem}-{safe}.docx"
    if not output_name.lower().endswith(".docx"):
        output_name += ".docx"
    out_path = OUTPUT_DIR / output_name

    doc = Document(str(template_path))
    _replace_everywhere(
        doc,
        {"%name%": name, "%mobile%": mobile, "%email%": email},
    )
    doc.save(str(out_path))
    return str(out_path)


if __name__ == "__main__":
    mcp.run()

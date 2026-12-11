"""把 PDF 加载成带章节名的页。章节来自书签，不靠模型生成。"""

from __future__ import annotations

import re
import warnings
from pathlib import Path

from pypdf import PdfReader

# "3. Control Statements" 这种是章标题；"3.1 Introduction" 是节。
_CHAPTER_TITLE = re.compile(r"^(\d+)\.\s+(?!\d)")
_SECTION = re.compile(r"^(\d+)\.\d+")
_APPENDIX = re.compile(r"^([A-Z]):\s+\S")


def load_pages(pdf_path: Path) -> list[dict]:
    warnings.filterwarnings("ignore", message=".*fontTools.*")
    reader = PdfReader(str(pdf_path))
    markers = _outline_markers(reader)
    pages = []
    for index, page in enumerate(reader.pages):
        text = (page.extract_text() or "").strip()
        if len(text) < 30:
            continue
        chapter, section = _label_for_page(index, markers)
        pages.append(
            {
                "page": index + 1,
                "chapter": chapter,
                "section": section,
                "text": text,
            }
        )
    return pages


def _outline_markers(reader: PdfReader) -> list[tuple[int, str]]:
    markers: list[tuple[int, str]] = []

    def walk(nodes) -> None:
        for node in nodes:
            if isinstance(node, list):
                walk(node)
                continue
            try:
                page = reader.get_destination_page_number(node)
            except Exception:
                continue
            title = (getattr(node, "title", None) or "").replace("\n", " ").strip()
            if page is None or not title:
                continue
            markers.append((page, title))

    walk(reader.outline or [])
    markers.sort(key=lambda item: item[0])
    return markers


def _label_for_page(page_index: int, markers: list[tuple[int, str]]) -> tuple[str, str]:
    chapter = "Front matter"
    section = "Front matter"
    for start, name in markers:
        if start > page_index:
            break
        section = name
        if _CHAPTER_TITLE.match(name) or _SECTION.match(name) or _APPENDIX.match(name):
            chapter = _chapter_name(name)
    return chapter, section


def _chapter_name(title: str) -> str:
    if _CHAPTER_TITLE.match(title):
        return title
    section = _SECTION.match(title)
    if section:
        return f"Chapter {section.group(1)}"
    appendix = _APPENDIX.match(title)
    if appendix and len(title) < 80:
        return f"Appendix {appendix.group(1)}"
    return title

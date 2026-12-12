"""把 PDF 读成一页一条记录。

落库的第一步只做这件事：抽出文字，并给每一页挂上章节名。
章节来自 PDF 书签，不是模型猜的。后面按章过滤、回答时标出处，都用这个字段。
"""

from __future__ import annotations

import re
import warnings
from pathlib import Path

from pypdf import PdfReader

# 章留书签原文，例如 "2 Web Service error codes"。收成 Chapter 2 的话，
# 回答时说不清是手册里的哪一节。
# 小节 "3.1 Troubleshooting..." 只换 section，章仍沿用编号 3 的那条上级标题。
_TOP_LEVEL = re.compile(r"^(\d+)(?:\.\s+(?!\d)|\s+(?!\d))")
_SUB_LEVEL = re.compile(r"^(\d+)\.\d+")


def load_pages(pdf_path: Path) -> list[dict]:
    """返回 [{page, chapter, section, text}, ...]。page 从 1 开始。"""
    # 有的 PDF 用了符号字体。缺 fontTools 时 pypdf 会刷一屏警告，正文仍能抽出。
    warnings.filterwarnings("ignore", message=".*fontTools.*")
    reader = PdfReader(str(pdf_path))
    # markers: (从 0 计的页码, 书签标题)，已按页码排序。
    markers = _outline_markers(reader)
    pages = []
    for index, page in enumerate(reader.pages):
        text = _extract_text(page)
        # 封面、空白页几乎没有字，留着只会变成无意义的向量。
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


def _extract_text(page) -> str:
    """按坐标抽正文，再把一行里的大段空白收成一个空格。

    这份手册很多单词之间没有空格字符，plain 抽取会粘成一长串，
    关键词检索对不上。layout 根据字的位置把空格补回来。
    """
    text = page.extract_text(extraction_mode="layout") or ""
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _outline_markers(reader: PdfReader) -> list[tuple[int, str]]:
    """把嵌套书签摊平成 (页码, 标题) 列表。"""
    markers: list[tuple[int, str]] = []

    def walk(nodes) -> None:
        for node in nodes:
            # pypdf 的 outline 是树：子书签放在 list 里。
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
    # 目录里有的书签页码是乱序的，按页码排好才能从左向右扫。
    markers.sort(key=lambda item: item[0])
    return markers


def _label_for_page(page_index: int, markers: list[tuple[int, str]]) -> tuple[str, str]:
    """给某一页找「当前节」和「当前章」。

    书签只标了起始页。某一页没有自己的书签时，用最后一个起始页不超过它的书签。
    没有编号的书签（封面、版权、目录）不换章。
    带小节号的书签只更新 section，章名回到同一数字开头的那条上级标题。
    """
    chapter = "Front matter"
    section = "Front matter"
    top_by_number: dict[str, str] = {}
    for start, name in markers:
        if start > page_index:
            break
        section = name
        sub = _SUB_LEVEL.match(name)
        if sub:
            parent = top_by_number.get(sub.group(1))
            if parent:
                chapter = parent
            continue
        top = _TOP_LEVEL.match(name)
        if top:
            chapter = name
            top_by_number[top.group(1)] = name
    return chapter, section

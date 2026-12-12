"""把 PDF 读成一页一条记录。

落库的第一步只做这件事：抽出文字，并给每一页挂上章节名。
章节来自 PDF 书签，不是模型猜的。后面过滤「只查第 3 章」就靠这个字段。
"""

from __future__ import annotations

import re
import warnings
from pathlib import Path

from pypdf import PdfReader

# 书签标题长这样：
#   "3. Introduction to Classes"  -> 章
#   "3.4 Account Class: ..."      -> 节，章号是小数点前的 3
#   "A: Operator Precedence"      -> 附录
# 索引里的单个字母 "A"、"B" 不匹配附录，避免把索引页当成新的一章。
_CHAPTER_TITLE = re.compile(r"^(\d+)\.\s+(?!\d)")
_SECTION = re.compile(r"^(\d+)\.\d+")
_APPENDIX = re.compile(r"^([A-Z]):\s+\S")


def load_pages(pdf_path: Path) -> list[dict]:
    """返回 [{page, chapter, section, text}, ...]。page 从 1 开始。"""
    # 这本书用了符号字体。缺 fontTools 时 pypdf 会刷一屏警告，正文仍能抽出。
    warnings.filterwarnings("ignore", message=".*fontTools.*")
    reader = PdfReader(str(pdf_path))
    # markers: (从 0 计的页码, 书签标题)，已按页码排序。
    markers = _outline_markers(reader)
    pages = []
    for index, page in enumerate(reader.pages):
        text = (page.extract_text() or "").strip()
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

    书签只标了起始页。第 125 页没有自己的书签时，用最后一个
    起始页 <= 125 的书签。这样 3.4 节从它的起始页一直管到 3.5 之前。

    「Summary」「Exercises」这种书签没有章号。遇到它们不换章，
    章名继续沿用前面那个带章号的书签，习题才不会从第 9 章里掉出去。
    """
    chapter = "Front matter"
    section = "Front matter"
    # markers 已按起始页排序，截断点可以二分。章名仍要从该点往前找：
    # Summary / Exercises 不带章号，不能直接拿二分命中的那一条。
    for start, name in markers:
        if start > page_index:
            break
        section = name
        if _CHAPTER_TITLE.match(name) or _SECTION.match(name) or _APPENDIX.match(name):
            chapter = _chapter_name(name)
    return chapter, section


def _chapter_name(title: str) -> str:
    """收成用来过滤的章名。书签原文留在 section，不放进这个字段。

    「1. Introduction...」和「1.1 Introduction」都必须得到 Chapter 1。
    章标题若原样留下，按 Chapter 1 过滤会漏掉章首页。
    """
    chapter = _CHAPTER_TITLE.match(title)
    if chapter:
        return f"Chapter {chapter.group(1)}"
    section = _SECTION.match(title)
    if section:
        return f"Chapter {section.group(1)}"
    appendix = _APPENDIX.match(title)
    if appendix and len(title) < 80:
        return f"Appendix {appendix.group(1)}"
    return title

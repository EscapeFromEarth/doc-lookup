"""把每一页的正文切成适合做向量的小块。

整页、整章塞进一个向量，语义会被平均掉，检索时对不上具体知识点。
这里用定长切块：大约 1000 个字符一块，相邻块重叠 200 个字符，
避免一句话正好被切在边界上。只在同一小节内拼接，不把两节混进一块。
"""

from __future__ import annotations


def chunk_pages(pages: list[dict], size: int = 1000, overlap: int = 200) -> list[dict]:
    """pages 来自 load_pages。返回带 id、章节和页码范围的块。"""
    chunks: list[dict] = []
    # buffer 里只放当前这一节的连续页。节一变就先把上一节切完。
    buffer: list[dict] = []

    def flush() -> None:
        if not buffer:
            return
        text, spans = _join_pages(buffer)
        head = buffer[0]
        for start, end in chunk_fixed(text, size=size, overlap=overlap):
            piece = text[start:end].strip()
            if not piece:
                continue
            # 一节可以有几十页。页码按这块文字实际落到的页来记，不标整节的起止。
            page_start, page_end = _pages_covering(spans, start, end)
            chunks.append(
                {
                    "text": piece,
                    "chapter": head["chapter"],
                    "section": head["section"],
                    "page_start": page_start,
                    "page_end": page_end,
                }
            )
        buffer.clear()

    for page in pages:
        if buffer and (
            page["chapter"] != buffer[0]["chapter"]
            or page["section"] != buffer[0]["section"]
        ):
            flush()
        buffer.append(page)
    flush()

    for index, chunk in enumerate(chunks):
        # id 要稳定、唯一。重写向量库时用同一套 id 覆盖旧块。
        chunk["id"] = f"chunk-{index:05d}"
    return chunks


def _join_pages(pages: list[dict]) -> tuple[str, list[tuple[int, int]]]:
    """拼成一串正文，并记下每一页从第几个字符开始。"""
    parts: list[str] = []
    spans: list[tuple[int, int]] = []
    cursor = 0
    for index, page in enumerate(pages):
        if index:
            parts.append("\n")
            cursor += 1
        spans.append((cursor, page["page"]))
        parts.append(page["text"])
        cursor += len(page["text"])
    return "".join(parts), spans


def _pages_covering(spans: list[tuple[int, int]], start: int, end: int) -> tuple[int, int]:
    """这块字符区间盖到的第一页和最后一页。"""
    page_start = spans[0][1]
    page_end = spans[0][1]
    for offset, page in spans:
        if offset <= start:
            page_start = page
        if offset < end:
            page_end = page
    return page_start, page_end


def chunk_fixed(text: str, size: int = 1000, overlap: int = 200) -> list[tuple[int, int]]:
    """滑动窗口切分，返回原文里的 [start, end)。下一块从上一块结尾往回退 overlap 个字符。

    不在这里 strip 整段。调用方用返回的下标去对页码，下标必须对着传入的原文。
    """
    if not text.strip():
        return []
    if len(text) <= size:
        return [(0, len(text))]

    spans: list[tuple[int, int]] = []
    start = 0
    while start < len(text):
        window_end = min(start + size, len(text))
        end = window_end
        if window_end < len(text):
            snapped = _snap_end(text, start, window_end)
            if snapped > start:
                end = snapped
        if text[start:end].strip():
            spans.append((start, end))
        if end >= len(text):
            break
        # 至少前进 1 个字符，避免重叠把 start 卡在原地。
        start = max(end - overlap, start + 1)
    return spans


def _snap_end(text: str, start: int, window_end: int) -> int:
    """尽量在段落、换行或空格处收尾，不要切在单词中间。

    只在窗口后 40% 里找断点。太靠前就切，块会变得过短。
    """
    window = text[start:window_end]
    floor = int(len(window) * 0.6)
    # rfind 取后 40% 里的最后一个断点，所以空格多也不会切在块的开头。
    # 先换行、后空格：有换行就不用空格；没有换行才在最后一个词边界停下。
    for separator in ("\n\n", "\n", " "):
        at = window.rfind(separator, floor)
        if at != -1:
            return start + at + len(separator)
    return window_end

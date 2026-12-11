"""定长切块，块与块之间保留重叠。同一节的文字才拼在一起，避免章节对错。"""

from __future__ import annotations


def chunk_pages(pages: list[dict], size: int = 1000, overlap: int = 200) -> list[dict]:
    chunks: list[dict] = []
    buffer: list[dict] = []

    def flush() -> None:
        if not buffer:
            return
        text = "\n".join(page["text"] for page in buffer)
        pieces = chunk_fixed(text, size=size, overlap=overlap)
        head = buffer[0]
        for piece in pieces:
            chunks.append(
                {
                    "text": piece,
                    "chapter": head["chapter"],
                    "section": head["section"],
                    "page_start": head["page"],
                    "page_end": buffer[-1]["page"],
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
        chunk["id"] = f"chunk-{index:05d}"
    return chunks


def chunk_fixed(text: str, size: int = 1000, overlap: int = 200) -> list[str]:
    text = text.strip()
    if not text:
        return []
    if len(text) <= size:
        return [text]

    pieces: list[str] = []
    start = 0
    while start < len(text):
        window_end = min(start + size, len(text))
        end = window_end
        if window_end < len(text):
            snapped = _snap_end(text, start, window_end)
            if snapped > start:
                end = snapped
        piece = text[start:end].strip()
        if piece:
            pieces.append(piece)
        if end >= len(text):
            break
        start = max(end - overlap, start + 1)
    return pieces


def _snap_end(text: str, start: int, window_end: int) -> int:
    window = text[start:window_end]
    floor = int(len(window) * 0.6)
    for separator in ("\n\n", "\n", " "):
        at = window.rfind(separator, floor)
        if at != -1:
            return start + at + len(separator)
    return window_end

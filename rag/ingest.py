"""把 C++ How to Program 切块后写入本地向量库。"""

from __future__ import annotations

from pathlib import Path

from rag.chunk import chunk_pages
from rag.load_book import load_pages
from rag.store import open_collection, upsert_chunks

ROOT = Path(__file__).resolve().parents[1]
PDF_PATH = ROOT / "data" / "books" / "cpp-how-to-program-10.pdf"
INDEX_DIR = ROOT / "data" / "chroma"


def main() -> None:
    if not PDF_PATH.exists():
        raise SystemExit(f"找不到书籍文件: {PDF_PATH}")

    pages = load_pages(PDF_PATH)
    chunks = chunk_pages(pages)
    chapters = sorted({page["chapter"] for page in pages})
    print(f"pages={len(pages)} chunks={len(chunks)} chapters={len(chapters)}")

    collection = open_collection(INDEX_DIR, reset=True)
    upsert_chunks(collection, chunks)
    print(f"stored={collection.count()} index={INDEX_DIR}")


if __name__ == "__main__":
    main()

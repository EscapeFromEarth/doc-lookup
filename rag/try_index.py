"""看一眼已经入库的块，并试着查几句。

运行：python -m rag.try_index
先随机打印几条原文和对应向量，再逐句输入问题。空行结束。
同一句会并排列出向量、BM25、以及向量:BM25 = 3:1 的混合结果。
向量很长，只打印前几个数和总维数。原文也只打印开头一段。
"""

from __future__ import annotations

import random
import sys
from pathlib import Path

# 直接 python rag/try_index.py 时，sys.path 里是 rag 目录，外面的包名 rag 找不到。
# 把项目根目录放进去，和 python -m rag.try_index 一样能 import rag。
if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from rag.bm25_search import BM25Index
from rag.hybrid import hybrid_search
from rag.store import open_collection, vector_search

ROOT = Path(__file__).resolve().parents[1]
INDEX_DIR = ROOT / "data" / "chroma"
TEXT_PREVIEW = 180
VECTOR_PREVIEW = 8


def main() -> None:
    collection = open_collection(INDEX_DIR)
    bm25 = BM25Index.from_collection(collection)
    print(f"stored={collection.count()}")
    show_random(collection, n=3)
    print("\n输入问题，看向量、BM25、混合检索各自的前 3 块。直接回车结束。")
    while True:
        query = input("query> ").strip()
        if not query:
            break
        show_hits(collection, bm25, query, k=3)


def show_random(collection, n: int) -> None:
    """从已入库的 id 里随机抽 n 条，把原文和向量都读出来。"""
    listed = collection.get(include=[])
    ids = _field(listed, "ids")
    if not ids:
        print("库是空的，先运行 python -m rag.ingest")
        return
    picked = random.sample(list(ids), k=min(n, len(ids)))
    # embeddings 不在默认返回里，要显式 include。只取抽中的几条，避免把整库向量读进内存。
    rows = collection.get(
        ids=picked,
        include=["documents", "metadatas", "embeddings"],
    )
    print(f"\n随机 {len(picked)} 条")
    _print_rows(rows)


def show_hits(collection, bm25: BM25Index, query: str, k: int) -> None:
    print(f"\nquery: {query}")
    # 三种都打出来，方便对照同一句在向量、关键词、3:1 混合下分别落到哪一节。
    runs = [
        ("vector", vector_search(collection, query, k=k), "distance"),
        ("bm25", bm25.search(query, k=k), "score"),
        ("hybrid", hybrid_search(collection, bm25, query, k=k), "rrf_score"),
    ]
    for name, hits, score_key in runs:
        print(f"\n{name}")
        if not hits:
            print("没有结果")
            continue
        for rank, hit in enumerate(hits, start=1):
            print(
                f"[{rank}] {score_key}={hit[score_key]:.4f} id={hit['id']} "
                f"chapter={hit['chapter']} section={hit['section']} "
                f"p{hit['page_start']}-{hit['page_end']}"
            )
            print(_clip(hit["text"], TEXT_PREVIEW))


def _print_rows(rows) -> None:
    ids = _field(rows, "ids")
    documents = _field(rows, "documents")
    metadatas = _field(rows, "metadatas")
    embeddings = _field(rows, "embeddings")
    for index, chunk_id in enumerate(ids):
        meta = metadatas[index] or {}
        print(
            f"\nid={chunk_id} chapter={meta.get('chapter', '')} "
            f"section={meta.get('section', '')} "
            f"p{meta.get('page_start')}-{meta.get('page_end')}"
        )
        print(_clip(documents[index] or "", TEXT_PREVIEW))
        print(_format_vector(embeddings[index] if embeddings is not None else None))


def _format_vector(vector) -> str:
    if vector is None:
        return "vector: <none>"
    values = [float(item) for item in vector]
    head = ", ".join(f"{item:.4f}" for item in values[:VECTOR_PREVIEW])
    return f"vector dim={len(values)} [{head}, ...]"


def _clip(text: str, limit: int) -> str:
    text = " ".join(text.split())
    if len(text) <= limit:
        return text
    return text[:limit] + "..."


def _field(result, name: str):
    """Chroma 的返回值有时是对象，有时能按下标取。两种都读。"""
    if isinstance(result, dict):
        return result.get(name)
    return getattr(result, name, None)


if __name__ == "__main__":
    main()

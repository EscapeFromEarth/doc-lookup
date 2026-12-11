"""把文本块写进本地向量库，并按余弦距离查出最接近的几块。

Chroma 自己做两件我们不手写的事：
1. 用默认的小嵌入模型把文字变成向量。
2. 用 HNSW 做近似最近邻，不用拿问题向量和每一块逐个算距离。

hnsw:space=cosine 表示距离按方向的差别算，不按向量长度。
这和课上语义检索用的余弦相似度是同一类比较。
"""

from __future__ import annotations

from pathlib import Path

import chromadb

COLLECTION = "cpp_how_to_program_10"


def open_collection(persist_dir: Path, reset: bool = False):
    """打开 data/chroma 里的集合。reset=True 时先删掉旧集合再重建。"""
    persist_dir.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=str(persist_dir))
    if reset:
        try:
            client.delete_collection(COLLECTION)
        except Exception:
            # 第一次入库时集合还不存在。
            pass
    return client.get_or_create_collection(
        name=COLLECTION,
        metadata={"hnsw:space": "cosine"},
    )


def upsert_chunks(collection, chunks: list[dict], batch_size: int = 64) -> None:
    """按 id 写入。同一 id 再次写入会覆盖，不会变成两条。

    一批 64 条：嵌入模型一次吃太多会占内存，太少则往返次数多。
    metadata 里只放章节和页码，这就是后面「按章过滤」用的字段。
    """
    total = len(chunks)
    for start in range(0, total, batch_size):
        batch = chunks[start : start + batch_size]
        print(f"upsert {start + len(batch)}/{total}", flush=True)
        collection.upsert(
            ids=[chunk["id"] for chunk in batch],
            documents=[chunk["text"] for chunk in batch],
            metadatas=[
                {
                    "chapter": chunk["chapter"],
                    "section": chunk["section"],
                    "page_start": chunk["page_start"],
                    "page_end": chunk["page_end"],
                }
                for chunk in batch
            ],
        )


def vector_search(collection, query: str, k: int = 5, chapter: str | None = None) -> list[dict]:
    """把问题也变成向量，取距离最近的 k 块。

    chapter 不为空时先按元数据过滤，再在这一章里做向量检索。
    distance 越小越接近。返回的 text 是原文字块，不是模型生成的回答。
    """
    where = {"chapter": chapter} if chapter else None
    found = collection.query(
        query_texts=[query],
        n_results=k,
        where=where,
        include=["metadatas", "distances", "documents"],
    )
    hits = []
    # Chroma 的结果是「每个问题一个列表」。这里每次只查一个问题，取第 0 个。
    ids = found.get("ids", [[]])[0]
    metadatas = found.get("metadatas", [[]])[0]
    distances = found.get("distances", [[]])[0]
    documents = found.get("documents", [[]])[0]
    for chunk_id, meta, distance, document in zip(ids, metadatas, distances, documents):
        hits.append(
            {
                "id": chunk_id,
                "distance": distance,
                "chapter": meta.get("chapter", ""),
                "section": meta.get("section", ""),
                "page_start": meta.get("page_start"),
                "page_end": meta.get("page_end"),
                "text": document,
            }
        )
    return hits

"""用 BM25 在已经切好的块上做关键词检索。

公式用 rank_bm25，不自己写打分循环，也不另起搜索服务。
语料来自 Chroma 里存的原文。按章过滤时只在这一章的块上建索引，
这样词的稀有程度不会被其他章稀释。
"""

from __future__ import annotations

import re

from rank_bm25 import BM25Okapi

_TOKEN = re.compile(r"[a-z0-9]+")


def tokenize(text: str) -> list[str]:
    return _TOKEN.findall(text.lower())


class BM25Index:
    """整库加载一次。k1、b 或章节变了才重建公式索引。"""

    def __init__(self, chunks: list[dict]):
        # 全书的块，按入库顺序。邻近块工具按 id 在这张表里找前后文。
        self.chunks = chunks

    @classmethod
    def from_collection(cls, collection) -> "BM25Index":
        rows = collection.get(include=["documents", "metadatas"])
        chunks = []
        for chunk_id, document, meta in zip(rows["ids"], rows["documents"], rows["metadatas"]):
            meta = meta or {}
            chunks.append(
                {
                    "id": chunk_id,
                    "text": document or "",
                    "chapter": meta.get("chapter", ""),
                    "section": meta.get("section", ""),
                    "page_start": meta.get("page_start"),
                    "page_end": meta.get("page_end"),
                }
            )
        return cls(chunks)

    def search(
        self,
        query: str,
        k: int = 5,
        chapter: str | None = None,
        k1: float = 1.5,
        b: float = 0.75,
    ) -> list[dict]:
        """返回分数从高到低的 k 块。score 是 BM25 分，不是向量距离。"""
        pool = self.chunks
        if chapter is not None:
            pool = [chunk for chunk in pool if chunk["chapter"] == chapter]
        if not pool or k <= 0:
            return []
        tokens = [tokenize(chunk["text"]) for chunk in pool]
        model = BM25Okapi(tokens, k1=k1, b=b)
        scores = model.get_scores(tokenize(query))
        order = sorted(range(len(pool)), key=lambda i: scores[i], reverse=True)[:k]
        hits = []
        for index in order:
            hit = dict(pool[index])
            hit["score"] = float(scores[index])
            hits.append(hit)
        return hits

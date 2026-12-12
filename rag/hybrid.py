"""向量检索和 BM25 各取一批候选，再用 RRF 合成 top k。"""

from __future__ import annotations

from rag.bm25_search import BM25Index
from rag.rrf import reciprocal_rank_fusion
from rag.store import vector_search

# 默认走混合检索。向量权重 3，BM25 权重 1，两路都会进 RRF。
DEFAULT_VECTOR_WEIGHT = 3.0
DEFAULT_BM25_WEIGHT = 1.0
CANDIDATE_K = 20


def hybrid_search(
    collection,
    bm25_index: BM25Index,
    query: str,
    k: int = 5,
    chapter: str | None = None,
    vector_weight: float = DEFAULT_VECTOR_WEIGHT,
    bm25_weight: float = DEFAULT_BM25_WEIGHT,
    k1: float = 1.5,
    b: float = 0.75,
) -> list[dict]:
    vector_hits = vector_search(collection, query, k=CANDIDATE_K, chapter=chapter)
    keyword_hits = bm25_index.search(query, k=CANDIDATE_K, chapter=chapter, k1=k1, b=b)
    by_id = {hit["id"]: hit for hit in vector_hits}
    for hit in keyword_hits:
        by_id.setdefault(hit["id"], hit)
    fused = reciprocal_rank_fusion(
        [
            [hit["id"] for hit in vector_hits],
            [hit["id"] for hit in keyword_hits],
        ],
        [vector_weight, bm25_weight],
        k,
    )
    results = []
    for chunk_id, score in fused:
        hit = dict(by_id[chunk_id])
        hit["rrf_score"] = score
        results.append(hit)
    return results

"""用固定题比较向量检索、BM25 和 RRF。

相关的定义：返回块的 chapter 等于题目里的章。
section_contains 只用来另外看有没有落到预期小节，不参与 Recall 和 Precision。
运行：python -m eval.run_retrieval

最近一次（20 题，k=5，RRF 权重向量:BM25 = 3:1，语料是 MyID 错误码手册）。
后 10 题是改写过的概念问法，不带错误码原文。这里的 recall 是命中率，不是课上的召回率：
vector: recall@5=0.950 precision@5=0.520 mrr=0.867 top1_section=14/20
bm25:   recall@5=0.950 precision@5=0.490 mrr=0.863 top1_section=15/20
rrf:    recall@5=1.000 precision@5=0.540 mrr=0.883 top1_section=14/20
"""

from __future__ import annotations

import json
from pathlib import Path

from rag.bm25_search import BM25Index
from rag.hybrid import hybrid_search
from rag.store import open_collection, vector_search

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "eval" / "cases.jsonl"
INDEX_DIR = ROOT / "data" / "chroma"
K = 5


def main() -> None:
    cases = [json.loads(line) for line in CASES.read_text(encoding="utf-8").splitlines() if line.strip()]
    collection = open_collection(INDEX_DIR)
    bm25 = BM25Index.from_collection(collection)
    methods = {
        "vector": lambda query: vector_search(collection, query, k=K),
        "bm25": lambda query: bm25.search(query, k=K),
        "rrf": lambda query: hybrid_search(collection, bm25, query, k=K),
    }
    print(f"cases={len(cases)} k={K}")
    for name, search in methods.items():
        recalls = []
        precisions = []
        reciprocal = []
        section_hits = 0
        for case in cases:
            hits = search(case["query"])
            flags = [hit["chapter"] == case["chapter"] for hit in hits]
            # 这里的 recall 不是「取回的相关块 / 该章全部块」。
            # 一道题只记 0 或 1：前 K 条里有没有目标章。平均后是命中率。
            recalls.append(1.0 if any(flags) else 0.0)
            precisions.append(sum(flags) / K)
            rank = next((i + 1 for i, ok in enumerate(flags) if ok), None)
            reciprocal.append(0.0 if rank is None else 1.0 / rank)
            if hits and case["section_contains"].lower() in hits[0]["section"].lower():
                section_hits += 1
        n = len(cases)
        print(
            f"{name}: recall@{K}={sum(recalls) / n:.3f} "
            f"precision@{K}={sum(precisions) / n:.3f} "
            f"mrr={sum(reciprocal) / n:.3f} "
            f"top1_section={section_hits}/{n}"
        )


if __name__ == "__main__":
    main()

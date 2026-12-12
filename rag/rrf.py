"""把多路排名合成一路。某一块没出现在某路结果里，那一路不加分。"""

from __future__ import annotations


def reciprocal_rank_fusion(
    rankings: list[list[str]],
    weights: list[float],
    limit: int,
) -> list[tuple[str, float]]:
    """rankings 里每个列表都是从好到差的 id。名次从 1 开始。

    分数是各路 weight / rank 的和。权重用来放大某一路，不另引库。
    """
    if len(rankings) != len(weights):
        raise ValueError("每一路排名都要有一个权重")
    scores: dict[str, float] = {}
    for ranking, weight in zip(rankings, weights):
        # start=1：最好的那条名次是 1，贡献 weight/1。从 0 开始会除零。
        for rank, chunk_id in enumerate(ranking, start=1):
            scores[chunk_id] = scores.get(chunk_id, 0.0) + weight / rank
    # items() 得到 (id, 分数)。item[1] 是分数，不是名次 1。
    ordered = sorted(scores.items(), key=lambda item: item[1], reverse=True)
    return ordered[:limit]

"""把文本块写进本地向量库，并按余弦距离查出最接近的几块。

Chroma 是一个嵌入式向量库，数据放在 data/chroma 目录，不另开数据库服务。
用到的三个概念：

- Client：连上这个目录的句柄，相当于打开库文件。
- Collection：库里的一张表。这里整本书放在一张表里，表名是 cpp_how_to_program_10。
- 一行记录有三部分：id、document（原文）、metadata（章节、页码）。
  向量不由我们填。写入 document 时，Chroma 用自带的小嵌入模型把文字变成向量，
  再用 HNSW 做近似最近邻，不用拿问题向量和每一块逐个算距离。

hnsw:space=cosine 表示距离按方向的差别算，不按向量长度。
这和课上语义检索用的余弦相似度是同一类比较。
"""

from __future__ import annotations

from pathlib import Path

import chromadb

COLLECTION = "cpp_how_to_program_10"


def open_collection(persist_dir: Path, reset: bool = False):
    """打开磁盘上的集合。reset=True 时先删掉旧表再重建。

    切块规则变了必须整表重做。Chroma 不会因为原文改了就自动重算旧行。
    """
    persist_dir.mkdir(parents=True, exist_ok=True)
    # PersistentClient 把索引写到 persist_dir，进程退出后还在。
    client = chromadb.PersistentClient(path=str(persist_dir))
    if reset:
        try:
            client.delete_collection(COLLECTION)
        except Exception:
            # 第一次入库时这张表还不存在，删除会失败，忽略即可。
            pass
    # 表已存在就打开，不存在就按 cosine 距离新建。
    # 距离算法写在表上，建表之后不能改，所以要改距离就得 reset。
    return client.get_or_create_collection(
        name=COLLECTION,
        metadata={"hnsw:space": "cosine"},
    )


def upsert_chunks(collection, chunks: list[dict], batch_size: int = 64) -> None:
    """按 id 写入。同一 id 再次写入会覆盖，不会变成两条。

    upsert 同时收三类等长列表，按下标对齐成一行：
    ids[i]、documents[i]、metadatas[i] 是同一块。
    我们不传向量。Chroma 看到 document 会自己做嵌入再存进去。

    一批 64 条：嵌入模型一次吃太多会占内存，太少则往返次数多。
    metadata 只能是字符串、数字或布尔值，所以章节和页码直接放这些字段。
    后面按章过滤用的就是 chapter，不是到原文里再搜一遍章名。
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

    query_texts 和写入时一样，只给原文，嵌入由库完成，用的是同一套模型。
    问题向量和块向量必须来自同一个模型，距离才有意义。
    where 是元数据过滤：先限定 chapter，再在剩下的块里做最近邻。
    distance 越小越接近。返回的 text 是当时写入的原文，不是模型生成的回答。
    """
    where = {"chapter": chapter} if chapter else None
    found = collection.query(
        query_texts=[query],
        n_results=k,
        where=where,
        # 不写 include 的话，有的版本默认不把原文带回。这里明确把三样都要回来。
        include=["metadatas", "distances", "documents"],
    )
    hits = []
    # query 可以一次查多个问题，所以每个字段都是「问题列表的列表」。
    # 这次只放了一个问题，结果在第 0 个问题下面。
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

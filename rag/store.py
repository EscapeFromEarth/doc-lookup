"""本地向量库。近邻索引用库自己的 HNSW，距离用余弦。"""

from __future__ import annotations

from pathlib import Path

import chromadb

COLLECTION = "cpp_how_to_program_10"


def open_collection(persist_dir: Path, reset: bool = False):
    persist_dir.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=str(persist_dir))
    if reset:
        try:
            client.delete_collection(COLLECTION)
        except Exception:
            pass
    return client.get_or_create_collection(
        name=COLLECTION,
        metadata={"hnsw:space": "cosine"},
    )


def upsert_chunks(collection, chunks: list[dict], batch_size: int = 64) -> None:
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
    where = {"chapter": chapter} if chapter else None
    found = collection.query(
        query_texts=[query],
        n_results=k,
        where=where,
        include=["metadatas", "distances", "documents"],
    )
    hits = []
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

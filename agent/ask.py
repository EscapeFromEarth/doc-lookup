"""按这份手册排查问题。先混合检索，再进入带两个工具的回答循环。

运行：python -m agent.ask
或：python -m agent.ask "What does error 2978 mean?"
模型名和密钥在项目根目录的 config.json，该文件不进仓库。
"""

from __future__ import annotations

import sys
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agent.loop import answer
from rag.bm25_search import BM25Index
from rag.store import open_collection

ROOT = Path(__file__).resolve().parents[1]
INDEX_DIR = ROOT / "data" / "chroma"
SAVE_DIR = ROOT / "data" / "saved"


def main() -> None:
    collection = open_collection(INDEX_DIR)
    bm25 = BM25Index.from_collection(collection)
    if len(sys.argv) > 1:
        print(answer(collection, bm25, " ".join(sys.argv[1:]), SAVE_DIR))
        return
    print("输入问题，直接回车结束。")
    while True:
        question = input("query> ").strip()
        if not question:
            break
        print(answer(collection, bm25, question, SAVE_DIR))
        print()


if __name__ == "__main__":
    main()

"""按这份手册排查问题。先混合检索，再进入带两个工具的回答循环。

运行：python -m agent.ask
或：python -m agent.ask "What does error 2978 mean?"
加上 --sample 时，把这一次各步的详情和耗时写到 data/traces/。
模型名和密钥在项目根目录的 config.json，该文件不进仓库。
"""

from __future__ import annotations

import sys
from pathlib import Path

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agent.loop import answer
from agent.trace import SampleTrace
from rag.bm25_search import BM25Index
from rag.store import open_collection

ROOT = Path(__file__).resolve().parents[1]
INDEX_DIR = ROOT / "data" / "chroma"
SAVE_DIR = ROOT / "data" / "saved"
TRACE_DIR = ROOT / "data" / "traces"


def main() -> None:
    # --sample 只决定要不要落抽样，不能当成问题的一部分。
    sample = "--sample" in sys.argv[1:]
    question_args = [arg for arg in sys.argv[1:] if arg != "--sample"]
    collection = open_collection(INDEX_DIR)
    bm25 = BM25Index.from_collection(collection)
    if question_args:
        _ask(collection, bm25, " ".join(question_args), sample)
        return
    print("输入问题，直接回车结束。")
    while True:
        question = input("query> ").strip()
        if not question:
            break
        _ask(collection, bm25, question, sample)
        print()


def _ask(collection, bm25, question: str, sample: bool) -> None:
    trace = SampleTrace(TRACE_DIR, question) if sample else None
    print(answer(collection, bm25, question, SAVE_DIR, trace=trace))
    if trace is not None and trace.path is not None:
        print(f"抽样：{trace.path.name}")


if __name__ == "__main__":
    main()

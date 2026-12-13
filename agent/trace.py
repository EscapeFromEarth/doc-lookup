"""抽样记录一次提问的各步详情和耗时。

不加 --sample 时不创建这个对象，也就不写文件。
一次提问一个 json，方便事后看检索命中了什么、哪一步慢。
"""

from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path


class SampleTrace:
    def __init__(self, directory: Path, question: str):
        self.directory = directory
        self.question = question
        self.steps: list[dict] = []
        self.path: Path | None = None

    def add(self, name: str, seconds: float, **detail) -> None:
        self.steps.append({"name": name, "seconds": round(seconds, 3), **detail})

    def finish(self, answer: str) -> Path:
        self.directory.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")[:19]
        self.path = self.directory / f"{stamp}-{_slug(self.question)}.json"
        tool_names = [step.get("tool") for step in self.steps if step["name"] == "tool"]
        payload = {
            "question": self.question,
            "saved": "save_lookup" in tool_names,
            "expanded": "expand_around" in tool_names,
            "seconds": round(sum(step["seconds"] for step in self.steps), 3),
            "answer": answer,
            "steps": self.steps,
        }
        self.path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return self.path


def _slug(text: str) -> str:
    cleaned = re.sub(r"[^\w]+", "-", text.strip().lower(), flags=re.UNICODE).strip("-")
    return (cleaned or "question")[:40]

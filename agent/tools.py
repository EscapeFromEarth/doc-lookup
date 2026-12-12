"""回答循环里的两个工具。检索不放在这里，它在循环开始前已经做完。

参数的类型和说明写在 Pydantic 模型里，和课上的 VoiceNote 一样。
openai.pydantic_function_tool 把这个模型收成工具 schema。
"""

from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path

from openai import pydantic_function_tool
from pydantic import BaseModel, Field

# 每块大约 1000 字符、重叠 200。长度写在 ExpandAround.radius 的说明里。
CHUNK_CHARS = 1000
CHUNK_OVERLAP = 200
MAX_RADIUS = 3


class SaveLookup(BaseModel):
    """用户明确表示要记下、保存或收藏这道题时才调用。没要求保存时不要调用。"""

    answer: str = Field(description="要保存的回答，须带章节和页码。")
    name: str = Field(default="", description="文件名用的短标题，可省略。")


class ExpandAround(BaseModel):
    """给定一块的 id，返回它前面和后面各 radius 块的原文。

    当前块在句子或处理办法写到一半被切断时调用，把后文补回来再作答。
    不要整章抽取。
    """

    chunk_id: str = Field(description="已给出的块 id，例如 chunk-01210。")
    radius: int = Field(
        default=1,
        description="前后各取几块，1 到 3，默认 1。每块大约 1000 字符，相邻块重叠 200。",
    )


class LookupTools:
    """保存路径和全书块表。"""

    def __init__(self, chunks: list[dict], question: str, save_dir: Path):
        ordered = sorted(chunks, key=lambda chunk: chunk["id"])
        self._ids = [chunk["id"] for chunk in ordered]
        self._by_id = {chunk["id"]: chunk for chunk in ordered}
        self.question = question
        self.save_dir = save_dir
        # 类上的说明和字段上的 Field 直接变成工具 schema，不用再手写转换。
        self.schemas = [
            pydantic_function_tool(SaveLookup, name="save_lookup"),
            pydantic_function_tool(ExpandAround, name="expand_around"),
        ]
        # 名字和函数对应。新增工具时在这里登记，call 不用再写分支。
        self._handlers = {
            "save_lookup": self.save_lookup,
            "expand_around": self.expand_around,
        }

    def call(self, name: str, arguments: dict) -> str:
        handler = self._handlers.get(name)
        if handler is None:
            return f"没有这个工具: {name}"
        # arguments 的键就是参数名。** 把它拆开，等价于 handler(answer=..., name=...)。
        try:
            return handler(**arguments)
        except TypeError as error:
            return f"参数对不上: {error}"

    def save_lookup(self, answer: str, name: str = "") -> str:
        text = answer.strip()
        if not text:
            return "没有可保存的回答。"
        self.save_dir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        slug = _slug(name or self.question)
        path = self.save_dir / f"{stamp}-{slug}.md"
        path.write_text(
            f"# {self.question}\n\n{text}\n",
            encoding="utf-8",
        )
        return f"已保存到 {path.name}"

    def expand_around(self, chunk_id: str, radius: int = 1) -> str:
        if chunk_id not in self._by_id:
            return f"没有 id 为 {chunk_id} 的块。"
        radius = min(max(radius, 1), MAX_RADIUS)
        center = self._ids.index(chunk_id)
        start = max(0, center - radius)
        end = min(len(self._ids), center + radius + 1)
        pieces = []
        for index in range(start, end):
            if index == center:
                continue
            chunk = self._by_id[self._ids[index]]
            pieces.append(_format_chunk(chunk))
        if not pieces:
            return "这一块没有相邻块。"
        return "\n\n".join(pieces)


def _format_chunk(chunk: dict) -> str:
    return (
        f"[{chunk['id']}] {chunk['chapter']} {chunk['section']} "
        f"p{chunk['page_start']}-{chunk['page_end']}\n{chunk['text']}"
    )


def _slug(title: str) -> str:
    cleaned = re.sub(r"[^\w]+", "-", title.strip().lower(), flags=re.UNICODE).strip("-")
    return (cleaned or "lookup")[:40]


def parse_arguments(raw: str) -> dict:
    try:
        value = json.loads(raw or "{}")
    except json.JSONDecodeError:
        return {}
    return value if isinstance(value, dict) else {}

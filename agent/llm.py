"""用 aisuite 调用聊天模型。模型名写成「供应商:模型」。

DeepSeek 和 OpenAI 走同一套聊天格式，aisuite 按供应商换地址和密钥。
这本书的知识靠检索注入，这里不微调模型。
模型名和密钥放在项目根目录的 config.json，该文件不进仓库。
没有这份配置时直接停，不编造回答。
"""

from __future__ import annotations

import json
from pathlib import Path

import aisuite as ai
from aisuite.provider import LLMError

# 查事实时压低随机性。top_p 再收一层，避免采样到很靠后的词。
TEMPERATURE = 0.2
TOP_P = 0.3
_CONFIG_PATH = Path(__file__).resolve().parents[1] / "config.json"


def chat(messages: list[dict], tools: list[dict] | None = None) -> dict:
    """返回一条普通 dict，形状和 OpenAI 的 assistant message 一样。

    aisuite 自己的返回值是对象。后面的工具循环只认 dict，所以在这里转好。
    """
    config = _load_config()
    client = ai.Client(provider_configs=config.get("providers") or {})
    kwargs = {"temperature": TEMPERATURE, "top_p": TOP_P}
    if tools:
        kwargs["tools"] = tools
    try:
        response = client.chat.completions.create(
            model=config["model"],
            messages=messages,
            **kwargs,
        )
    except ValueError as error:
        raise SystemExit(str(error)) from error
    except LLMError as error:
        raise SystemExit(f"模型接口失败: {error}") from error
    message = response.choices[0].message
    result = {
        "role": message.role or "assistant",
        "content": message.content or "",
    }
    if message.tool_calls:
        result["tool_calls"] = [
            {
                "id": call.id,
                "type": "function",
                "function": {
                    "name": call.function.name,
                    "arguments": call.function.arguments,
                },
            }
            for call in message.tool_calls
        ]
    return result


def _load_config() -> dict:
    if not _CONFIG_PATH.exists():
        raise SystemExit(f"没有 {_CONFIG_PATH.name}，不调用模型。")
    config = json.loads(_CONFIG_PATH.read_text(encoding="utf-8"))
    if not config.get("model") or not config.get("providers"):
        raise SystemExit("config.json 需要 model 和 providers。")
    return config

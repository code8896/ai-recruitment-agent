from __future__ import annotations

import json
import re
from typing import Any


class LLMClient:
    """小封装：要求模型只返回 JSON；失败时返回 None，由规则兜底。

    这里采用懒加载 openai 包：没有配置 API Key 时，本项目不依赖 LLM，
    仍可直接运行本地规则版 Demo。
    """

    def __init__(self, api_key: str | None, model: str):
        self.model = model
        self.client = None
        if api_key:
            try:
                from openai import OpenAI

                self.client = OpenAI(api_key=api_key)
            except Exception:
                self.client = None

    @property
    def enabled(self) -> bool:
        return self.client is not None

    def complete_json(self, system_prompt: str, user_prompt: str, schema_hint: dict[str, Any]) -> dict[str, Any] | None:
        if not self.client:
            return None

        prompt = f"""
请严格返回 JSON，不要返回 Markdown，不要返回解释。
JSON 字段结构参考：
{json.dumps(schema_hint, ensure_ascii=False, indent=2)}

用户输入：
{user_prompt}
""".strip()

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                temperature=0.2,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt},
                ],
            )
            content = response.choices[0].message.content or ""
            return _parse_json_object(content)
        except Exception:
            return None


def _parse_json_object(text: str) -> dict[str, Any] | None:
    text = text.strip()
    if not text:
        return None
    try:
        data = json.loads(text)
        return data if isinstance(data, dict) else None
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", text, flags=re.S)
        if not match:
            return None
        try:
            data = json.loads(match.group(0))
            return data if isinstance(data, dict) else None
        except json.JSONDecodeError:
            return None

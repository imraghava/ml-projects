"""LLM providers behind one interface.

Azure OpenAI, OpenAI and the Hugging Face Inference router all speak the OpenAI
chat-completions protocol, so a single client class covers all three. The
provider is picked from environment variables; with none set, the agent falls
back to extractive answers and the system still works end to end.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from typing import Protocol


@dataclass
class ToolCall:
    id: str
    name: str
    arguments: dict


@dataclass
class LLMReply:
    content: str = ""
    tool_calls: list[ToolCall] = field(default_factory=list)


class LLM(Protocol):
    name: str

    def chat(self, messages: list[dict], tools: list[dict] | None = None) -> LLMReply: ...


class OpenAICompatibleLLM:
    def __init__(self, client, model: str, name: str, temperature: float = 0.1, max_tokens: int = 700):
        self.client, self.model, self.name = client, model, name
        self.temperature, self.max_tokens = temperature, max_tokens

    def chat(self, messages: list[dict], tools: list[dict] | None = None) -> LLMReply:
        kwargs = {
            "model": self.model,
            "messages": messages,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
        }
        if tools:
            kwargs.update(tools=tools, tool_choice="auto")
        msg = self.client.chat.completions.create(**kwargs).choices[0].message
        calls = []
        for tc in msg.tool_calls or []:
            try:
                args = json.loads(tc.function.arguments or "{}")
            except json.JSONDecodeError:
                args = {}
            calls.append(ToolCall(tc.id, tc.function.name, args))
        return LLMReply(msg.content or "", calls)


def llm_from_env(env: dict | None = None) -> LLM | None:
    """Pick a provider from the environment. Precedence: explicit LLM_PROVIDER, then Azure, OpenAI, HF."""
    env = os.environ if env is None else env
    provider = env.get("LLM_PROVIDER", "").lower()
    if provider == "none":
        return None

    from openai import AzureOpenAI, OpenAI

    if provider in ("", "azure") and env.get("AZURE_OPENAI_ENDPOINT") and env.get("AZURE_OPENAI_API_KEY"):
        deployment = env.get("AZURE_OPENAI_DEPLOYMENT", "gpt-4o-mini")
        client = AzureOpenAI(
            azure_endpoint=env["AZURE_OPENAI_ENDPOINT"],
            api_key=env["AZURE_OPENAI_API_KEY"],
            api_version=env.get("AZURE_OPENAI_API_VERSION", "2024-10-21"),
        )
        return OpenAICompatibleLLM(client, deployment, f"Azure OpenAI · {deployment}")
    if provider in ("", "openai") and env.get("OPENAI_API_KEY"):
        model = env.get("LLM_MODEL", "gpt-4o-mini")
        return OpenAICompatibleLLM(OpenAI(api_key=env["OPENAI_API_KEY"]), model, f"OpenAI · {model}")
    if provider in ("", "hf") and env.get("HF_TOKEN"):
        model = env.get("LLM_MODEL", "Qwen/Qwen2.5-7B-Instruct")
        client = OpenAI(base_url="https://router.huggingface.co/v1", api_key=env["HF_TOKEN"])
        return OpenAICompatibleLLM(client, model, f"Hugging Face · {model.split('/')[-1]}")
    return None

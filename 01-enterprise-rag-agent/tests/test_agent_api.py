import pytest
from fastapi.testclient import TestClient

from ragagent import api
from ragagent.agent import REFUSAL, RagAgent, parse_citations
from ragagent.llm import LLMReply, ToolCall, llm_from_env


class ScriptedLLM:
    """Plays back fixed replies so the agent loop can be tested without a network call."""

    name = "scripted"

    def __init__(self, replies, fail_with_tools=False):
        self.replies, self.fail_with_tools, self.calls = list(replies), fail_with_tools, []

    def chat(self, messages, tools=None):
        self.calls.append({"messages": messages, "tools": tools})
        if tools and self.fail_with_tools:
            raise RuntimeError("tools not supported")
        return self.replies.pop(0)


def test_parse_citations_ignores_unknown_numbers():
    assert parse_citations("A [1]. B [2, 3]. C [9].", {1, 2, 3}) == [1, 2, 3]


def test_guardrail_refuses_without_calling_llm(toy_retriever):
    llm = ScriptedLLM([])
    ans = RagAgent(toy_retriever, llm).answer("What is the capital of France?")
    assert ans.refused and ans.text == REFUSAL and llm.calls == []


def test_extractive_answer_is_cited(toy_retriever):
    ans = RagAgent(toy_retriever, min_coverage=0.3).answer("How do I return a 404 error with HTTPException?")
    assert not ans.refused and ans.cited
    assert ans.cited_sources[0].chunk.page == "errors"


def test_agent_runs_follow_up_search_then_cites(toy_retriever):
    llm = ScriptedLLM(
        [
            LLMReply("", [ToolCall("c1", "search_docs", {"query": "Docker image uvicorn"})]),
            LLMReply("Write a Dockerfile that runs uvicorn [7]. Raise HTTPException for errors [1]."),
        ]
    )
    agent = RagAgent(toy_retriever, llm, k=3, min_coverage=0.3)
    ans = agent.answer("How do I return errors with HTTPException and also deploy with Docker?")
    assert any("search_docs" in step for step in ans.trace)
    assert llm.calls[1]["messages"][-1]["role"] == "tool"
    assert 1 in ans.cited and ans.grounded
    assert 7 not in ans.cited  # invented citation numbers are dropped


def test_agent_flags_answers_without_citations(toy_retriever):
    llm = ScriptedLLM([LLMReply("Just trust me.")])
    ans = RagAgent(toy_retriever, llm, min_coverage=0.3).answer("How do I upload files with UploadFile?")
    assert not ans.grounded and not ans.refused


def test_agent_falls_back_when_tools_unsupported(toy_retriever):
    llm = ScriptedLLM([LLMReply("Use UploadFile [1].")], fail_with_tools=True)
    ans = RagAgent(toy_retriever, llm, min_coverage=0.3).answer("How do I upload files with UploadFile?")
    assert ans.grounded and any("tool calling unavailable" in s for s in ans.trace)


@pytest.mark.parametrize(
    ("env", "expected"),
    [
        ({}, None),
        ({"LLM_PROVIDER": "none", "OPENAI_API_KEY": "x"}, None),
        ({"OPENAI_API_KEY": "sk-test"}, "OpenAI"),
        ({"HF_TOKEN": "hf_test"}, "Hugging Face"),
        (
            {"AZURE_OPENAI_ENDPOINT": "https://x.openai.azure.com", "AZURE_OPENAI_API_KEY": "k", "HF_TOKEN": "h"},
            "Azure OpenAI",
        ),
    ],
)
def test_provider_selection(env, expected):
    llm = llm_from_env(env)
    assert (llm is None) if expected is None else llm.name.startswith(expected)


def test_api_ask_and_health(toy_retriever, monkeypatch):
    agent = RagAgent(toy_retriever, min_coverage=0.3)
    monkeypatch.setattr(api, "get_agent", lambda: agent)
    client = TestClient(api.app)
    assert client.get("/health").json()["chunks"] == 6
    body = client.post("/ask", json={"question": "How do I upload files?"}).json()
    assert body["citations"] and body["citations"][0]["url"].startswith("https://example.test/")
    assert client.post("/ask", json={"question": "hi"}).status_code == 422

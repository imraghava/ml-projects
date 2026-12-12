"""Grounded question-answering agent.

Flow for every question:
1. Retrieve with hybrid search.
2. Guardrail: if nothing relevant is found, refuse before spending an LLM call.
3. With an LLM: give it the top excerpts plus a ``search_docs`` tool, so it can
   run follow-up searches for multi-part questions (agentic retrieval), and
   require a numbered citation for every claim.
   Without an LLM: return the most relevant sentences, still cited.
4. Validate citations: an answer that cites nothing is flagged as ungrounded.
"""

from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass, field

import numpy as np

from .ingest import Chunk
from .llm import LLM
from .retrieval import HybridRetriever, tokenize

REFUSAL = "I couldn't find this in the documentation."
# Threshold tuned by `rag-agent eval` (stratified 5-fold CV, keeps 95% of answerable questions).
DEFAULT_MIN_COVERAGE = 0.48

SYSTEM_PROMPT = f"""You are an engineering knowledge assistant for the team's FastAPI documentation.

Rules:
- Answer ONLY from the numbered documentation excerpts you are given or retrieve with the search_docs tool.
- Cite every factual sentence with its excerpt number, like [2]. Never invent citation numbers.
- If the excerpts do not answer the question, call search_docs with a sharper query (at most twice).
  If it is still not covered, reply exactly: "{REFUSAL}"
- Be concise. When the docs show code for the task, include a short example.
"""

SEARCH_TOOL = {
    "type": "function",
    "function": {
        "name": "search_docs",
        "description": "Search the documentation. Use for follow-up or multi-part questions.",
        "parameters": {
            "type": "object",
            "properties": {"query": {"type": "string", "description": "A focused search query"}},
            "required": ["query"],
        },
    },
}


@dataclass
class Source:
    number: int
    chunk: Chunk
    score: float


@dataclass
class Answer:
    text: str
    sources: list[Source]
    cited: list[int]
    refused: bool
    grounded: bool
    engine: str
    trace: list[str] = field(default_factory=list)
    latency_ms: float = 0.0

    @property
    def cited_sources(self) -> list[Source]:
        return [s for s in self.sources if s.number in self.cited]


class SourceRegistry:
    """Gives every retrieved chunk a stable citation number for the whole conversation turn."""

    def __init__(self):
        self.by_id: dict[str, Source] = {}

    def add(self, chunk: Chunk, score: float) -> Source:
        if chunk.id not in self.by_id:
            self.by_id[chunk.id] = Source(len(self.by_id) + 1, chunk, score)
        return self.by_id[chunk.id]

    def render(self, sources: list[Source]) -> str:
        return "\n\n".join(f"[{s.number}] {s.chunk.header}\n{s.chunk.text}" for s in sources)

    @property
    def all(self) -> list[Source]:
        return sorted(self.by_id.values(), key=lambda s: s.number)


def parse_citations(text: str, valid: set[int]) -> list[int]:
    found = {int(n) for group in re.findall(r"\[(\d+(?:\s*,\s*\d+)*)\]", text) for n in group.split(",")}
    return sorted(found & valid)


class RagAgent:
    def __init__(
        self,
        retriever: HybridRetriever,
        llm: LLM | None = None,
        k: int = 5,
        mode: str = "hybrid",
        min_coverage: float = DEFAULT_MIN_COVERAGE,
        max_steps: int = 4,
    ):
        self.retriever, self.llm, self.k, self.mode = retriever, llm, k, mode
        self.min_coverage, self.max_steps = min_coverage, max_steps

    @property
    def engine(self) -> str:
        return self.llm.name if self.llm else "Extractive (no LLM key set)"

    def in_scope(self, coverage: float) -> bool:
        return coverage >= self.min_coverage

    def answer(self, question: str) -> Answer:
        start = time.perf_counter()
        registry = SourceRegistry()
        result = self.retriever.search(question, self.k, self.mode)
        trace = [f"search({question!r}) → {len(result.hits)} hits, query coverage {result.coverage:.2f}"]
        for h in result.hits:
            registry.add(h.chunk, h.score)

        if not self.in_scope(result.coverage):
            trace.append("guardrail: no relevant documentation → refuse without calling the LLM")
            ans = Answer(REFUSAL, [], [], True, True, self.engine, trace)
        elif self.llm is None:
            ans = self._extractive(question, registry, trace)
        else:
            ans = self._agentic(question, registry, trace)
        ans.latency_ms = (time.perf_counter() - start) * 1000
        return ans

    # ------------------------------------------------------------------ LLM path
    def _search_tool(self, query: str, registry: SourceRegistry, trace: list[str]) -> str:
        result = self.retriever.search(query, self.k, self.mode)
        trace.append(f"search_docs({query!r}) → {len(result.hits)} hits")
        return registry.render([registry.add(h.chunk, h.score) for h in result.hits])

    def _agentic(self, question: str, registry: SourceRegistry, trace: list[str]) -> Answer:
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": f"Documentation excerpts:\n\n{registry.render(registry.all)}\n\nQuestion: {question}",
            },
        ]
        tools = [SEARCH_TOOL]
        text = ""
        for step in range(self.max_steps):
            try:
                reply = self.llm.chat(messages, tools=tools if step < self.max_steps - 1 else None)
            except Exception as exc:  # provider/model without tool support: retry plainly
                if tools is None:
                    raise
                trace.append(f"tool calling unavailable ({type(exc).__name__}); answering from first retrieval")
                tools = None
                continue
            if not reply.tool_calls:
                text = reply.content.strip()
                break
            messages.append(
                {
                    "role": "assistant",
                    "content": reply.content or None,
                    "tool_calls": [
                        {
                            "id": tc.id,
                            "type": "function",
                            "function": {"name": tc.name, "arguments": json.dumps(tc.arguments)},
                        }
                        for tc in reply.tool_calls
                    ],
                }
            )
            for tc in reply.tool_calls:
                query = str(tc.arguments.get("query", question))
                content = self._search_tool(query, registry, trace) if tc.name == "search_docs" else "Unknown tool"
                messages.append({"role": "tool", "tool_call_id": tc.id, "content": content})
        text = text or REFUSAL
        refused = REFUSAL.lower().rstrip(".") in text.lower()
        cited = parse_citations(text, {s.number for s in registry.all})
        trace.append(f"answer: {len(cited)} citation(s){'' if cited or refused else ' — flagged as ungrounded'}")
        return Answer(text, registry.all, cited, refused, refused or bool(cited), self.engine, trace)

    # ----------------------------------------------------------- extractive path
    def _extractive(self, question: str, registry: SourceRegistry, trace: list[str]) -> Answer:
        q_terms = set(tokenize(question))
        idf = self.retriever.bm25.idf
        vocab = self.retriever.bm25.vectorizer.vocabulary_
        candidates = []
        for src in registry.all[:3]:
            prose = re.sub(r"```.*?```", " ", src.chunk.text, flags=re.S)
            for sent in re.split(r"(?<=[.!?])\s+|\n+", prose):
                sent = sent.strip(" *-")
                terms = set(tokenize(sent))
                if len(sent.split()) < 6 or not terms:
                    continue
                overlap = sum(float(idf[vocab[t]]) for t in q_terms & terms if t in vocab)
                candidates.append((overlap / np.sqrt(len(terms)) + 0.15 * (4 - src.number), src.number, sent))
        picked = sorted(candidates, reverse=True)[:3]
        if not picked:
            return Answer(REFUSAL, registry.all, [], True, True, self.engine, trace)
        lines = [f"- {s} [{n}]" for _, n, s in picked]
        code = re.search(r"```python\n(.*?)```", registry.all[0].chunk.text, flags=re.S)
        if code and len(code.group(1).splitlines()) <= 18:
            lines.append(f"\nExample from the docs [1]:\n```python\n{code.group(1).rstrip()}\n```")
        text = "Here is what the documentation says:\n\n" + "\n".join(lines)
        cited = sorted({n for _, n, _ in picked} | ({1} if code else set()))
        trace.append(f"extractive answer from {len(cited)} source(s)")
        return Answer(text, registry.all, cited, False, True, self.engine, trace)

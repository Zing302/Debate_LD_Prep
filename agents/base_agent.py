"""
Base Agent class — Shared foundation for all LD debate agents.

Each agent wraps an LLM with a specialized system prompt,
domain-specific tools, and shared memory access.
"""

from __future__ import annotations

import os
from abc import ABC, abstractmethod
from typing import Any, Optional

from dotenv import load_dotenv

load_dotenv()


class BaseAgent(ABC):
    """Abstract base class for all debate prep agents."""

    def __init__(
        self,
        name: str,
        model: str = "claude-sonnet-4-20250514",
        provider: str = "anthropic",
        temperature: float = 0.7,
    ):
        self.name = name
        self.model = model
        self.provider = provider
        self.temperature = temperature
        self._client = None
        self._system_prompt = self._build_system_prompt() + self._load_circuit_knowledge(name)

    # Agents that benefit from circuit knowledge injection
    _CIRCUIT_KNOWLEDGE_AGENTS = {"Case Builder", "Strategy", "Topic Monitor"}

    @staticmethod
    def _load_circuit_knowledge(agent_name: str = "") -> str:
        """
        Load a condensed circuit knowledge reference for relevant agents only.
        Injects only sections 1 (terminology) and 4 (meta) to stay within token limits.
        """
        from pathlib import Path
        if agent_name not in {"Case Builder"}:
            return ""
        knowledge_path = Path(__file__).parent.parent / "data" / "circuit_knowledge.md"
        if not knowledge_path.exists():
            return ""
        full_text = knowledge_path.read_text()
        # Extract only sections 1 and 4 (terminology + meta) to keep tokens low
        lines = full_text.split("\n")
        selected, in_section, section_count = [], False, 0
        for line in lines:
            if line.startswith("## Section"):
                section_num = line.strip().split()[2].rstrip(":")
                in_section = section_num in ("1", "4")
                if in_section:
                    section_count += 1
            if in_section:
                selected.append(line)
        condensed = "\n".join(selected)
        # Hard cap at ~1500 words
        words = condensed.split()
        if len(words) > 1500:
            condensed = " ".join(words[:1500]) + "\n[truncated]"
        return "\n\n---\n## CIRCUIT KNOWLEDGE (terminology + meta)\n" + condensed

    @abstractmethod
    def _build_system_prompt(self) -> str:
        """Build the specialized system prompt for this agent."""
        ...

    @abstractmethod
    async def run(self, user_input: str, context: dict | None = None) -> str:
        """Execute the agent's primary task."""
        ...

    def _get_client(self):
        """Lazy-load the LLM client."""
        if self._client is not None:
            return self._client

        if self.provider == "openai":
            from openai import OpenAI
            self._client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        elif self.provider == "anthropic":
            from anthropic import Anthropic
            self._client = Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
        else:
            raise ValueError(f"Unsupported provider: {self.provider}")

        return self._client

    def _chat(
        self,
        messages: list[dict[str, str]],
        temperature: float | None = None,
        max_tokens: int = 8096,
    ) -> str:
        """Send a chat completion request to the LLM."""
        client = self._get_client()
        temp = temperature if temperature is not None else self.temperature

        if self.provider == "openai":
            resp = client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": self._system_prompt},
                    *messages,
                ],
                temperature=temp,
                max_tokens=max_tokens,
            )
            return resp.choices[0].message.content or ""

        elif self.provider == "anthropic":
            resp = client.messages.create(
                model=self.model,
                system=self._system_prompt,
                messages=messages,
                temperature=temp,
                max_tokens=max_tokens,
            )
            return resp.content[0].text

        return ""

    def ask(self, question: str, context: str = "") -> str:
        """Simple synchronous question-answer interface."""
        messages = []
        if context:
            messages.append({
                "role": "user",
                "content": f"Context:\n{context}\n\n---\n\n{question}",
            })
        else:
            messages.append({"role": "user", "content": question})

        return self._chat(messages)

    def stream_ask(self, question: str, context: str = ""):
        """Streaming version of ask() — yields text chunks as they arrive."""
        messages = []
        if context:
            messages.append({
                "role": "user",
                "content": f"Context:\n{context}\n\n---\n\n{question}",
            })
        else:
            messages.append({"role": "user", "content": question})

        yield from self._stream_chat(messages)

    def _stream_chat(self, messages: list[dict[str, str]], max_tokens: int = 8096):
        """Stream a chat completion — yields text chunks."""
        client = self._get_client()

        if self.provider == "anthropic":
            with client.messages.stream(
                model=self.model,
                system=self._system_prompt,
                messages=messages,
                temperature=self.temperature,
                max_tokens=max_tokens,
            ) as stream:
                for text in stream.text_stream:
                    yield text

        elif self.provider == "openai":
            stream = client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": self._system_prompt},
                    *messages,
                ],
                temperature=self.temperature,
                max_tokens=max_tokens,
                stream=True,
            )
            for chunk in stream:
                delta = chunk.choices[0].delta.content
                if delta:
                    yield delta

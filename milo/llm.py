import asyncio
import logging
import re
import time
from dataclasses import dataclass
from typing import Any, Protocol

log = logging.getLogger("milo.llm")

THINK = re.compile(r"<think>.*?</think>", re.DOTALL)


class LLM(Protocol):
    async def complete(self, messages: list[dict[str, Any]], *, model: str, max_tokens: int, temperature: float) -> str: ...


class BudgetExceeded(Exception):
    pass


class DailyBudget:
    """Counts tokens per UTC day and refuses new calls once the limit is reached."""

    def __init__(self, limit: int, clock=time.time):
        self.limit = limit
        self.clock = clock
        self.day = ""
        self.used = 0

    def _roll(self) -> None:
        today = time.strftime("%Y-%m-%d", time.gmtime(self.clock()))
        if today != self.day:
            self.day, self.used = today, 0

    def check(self) -> None:
        self._roll()
        if self.used >= self.limit:
            raise BudgetExceeded(f"daily token limit of {self.limit} reached")

    def add(self, tokens: int) -> None:
        self._roll()
        self.used += tokens


class OpenAICompatible:
    """Thin wrapper over the OpenAI SDK with retries on rate limits and timeouts."""

    def __init__(self, api_key: str, base_url: str, budget: DailyBudget, retries: int = 3):
        from openai import AsyncOpenAI

        self.client = AsyncOpenAI(api_key=api_key, base_url=base_url, timeout=20.0)
        self.budget = budget
        self.retries = retries

    async def complete(self, messages, *, model, max_tokens, temperature) -> str:
        from openai import APIConnectionError, APITimeoutError, RateLimitError

        self.budget.check()
        for attempt in range(self.retries):
            try:
                res = await self.client.chat.completions.create(
                    model=model, messages=messages, max_tokens=max_tokens, temperature=temperature
                )
            except (RateLimitError, APITimeoutError, APIConnectionError) as e:
                wait = 2 ** attempt
                log.warning("%s on %s, retrying in %ss", type(e).__name__, model, wait)
                await asyncio.sleep(wait)
                continue
            if res.usage:
                self.budget.add(res.usage.total_tokens)
            text = res.choices[0].message.content or ""
            # some reasoning models leave their scratchpad in the reply
            return THINK.sub("", text).strip()
        raise RuntimeError(f"{model} did not answer after {self.retries} attempts")


@dataclass(frozen=True)
class Models:
    """Which model does which job. Cheap and fast for classification, the good one for replies."""

    chat: str
    vision: str
    fast: str

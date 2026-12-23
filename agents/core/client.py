"""One model boundary. No automatic retry or fallback provider."""

from dataclasses import dataclass
from typing import Protocol

from agents.core.budget import Rates, StopError


@dataclass(frozen=True)
class Reply:
    """Raw structured response pending validation, with reported billable usage."""

    text: str
    inputs: int
    outputs: int


class ModelClient(Protocol):
    """The host supplies the only allowed model and the remaining deadline."""

    async def complete(
        self, prompt: str, schema: dict[str, object], rates: Rates, timeout: float
    ) -> Reply:
        """Return one response without executing model-proposed operations."""
        ...


class Scripted:
    """Offline client with no credentials or provider initialization."""

    def __init__(self, *replies: Reply | Exception):
        self.replies = iter(replies)
        self.calls = 0

    async def complete(
        self, prompt: str, schema: dict[str, object], rates: Rates, timeout: float
    ) -> Reply:
        """Consume exactly one scripted entry."""
        self.calls += 1
        entry = next(self.replies)
        if isinstance(entry, Exception):
            raise entry
        return entry


class AnthropicAdapter:
    """Host-only adapter. No public live launcher or automatic credential discovery."""

    def __init__(self, *, approved_rates: Rates, api_key: str):
        if not api_key:
            raise StopError("unauthorized")
        self.approved = approved_rates
        self._key = api_key

    async def complete(
        self, prompt: str, schema: dict[str, object], rates: Rates, timeout: float
    ) -> Reply:
        """Use structured messages and reject any unpriced billing dimensions."""
        from anthropic import AsyncAnthropic

        if rates != self.approved or timeout <= 0:
            raise StopError("unauthorized")
        async with AsyncAnthropic(
            api_key=self._key, base_url="https://api.anthropic.com", max_retries=0, timeout=timeout
        ) as sdk:
            response = await sdk.messages.create(
                model=rates.model,
                max_tokens=rates.output_limit,
                service_tier="standard_only",
                messages=[{"role": "user", "content": prompt}],
                output_config={
                    "effort": "low",
                    "format": {"type": "json_schema", "schema": schema},
                },
            )
        u = response.usage
        if (
            response.model != rates.model
            or u.cache_creation_input_tokens
            or u.cache_read_input_tokens
            or u.server_tool_use is not None
            or u.service_tier not in (None, "standard")
            or u.speed not in (None, "standard")
        ):
            raise StopError("usage_unknown")
        text = ""
        # Adaptive thinking can precede the only structured text block.
        blocks = [b for b in response.content if b.type not in ("thinking", "redacted_thinking")]
        if response.stop_reason == "end_turn" and len(blocks) == 1 and blocks[0].type == "text":
            text = blocks[0].text
        return Reply(text, u.input_tokens, u.output_tokens)

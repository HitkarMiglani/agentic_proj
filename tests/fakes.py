from collections.abc import Sequence

from apps.api.llm import RewriteRequest
from engine.errors import LLMUnavailable
from engine.models import ParsedJD


class FakeLLM:
    """Scriptable stand-in for the gateway; tests set `jd` and `rewrites`."""

    def __init__(self) -> None:
        self.jd: ParsedJD | None = None
        self.rewrites: dict[str, list[str]] = {}
        self.down = False

    async def parse_jd(self, text: str) -> ParsedJD:
        if self.down or self.jd is None:
            raise LLMUnavailable("The language model is unavailable")
        return self.jd

    async def rewrite_bullets(self, requests: Sequence[RewriteRequest]) -> list[list[str]]:
        if self.down:
            raise LLMUnavailable("The language model is unavailable")
        return [self.rewrites.get(r.fact_text, []) for r in requests]

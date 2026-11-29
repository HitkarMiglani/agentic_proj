import re
from collections.abc import Sequence

_TOKEN = re.compile(r"[a-z0-9][a-z0-9+#.\-]*")


def tokenize(text: str) -> list[str]:
    return [t.rstrip(".-") for t in _TOKEN.findall(text.lower()) if t.rstrip(".-")]


def fact_text(verb: str, what: str, how: str, tools: Sequence[str], metric: str) -> str:
    """F-02: "{action_verb} {what} {how} using {tools}. {metric_text}"."""
    body = " ".join(part for part in (verb.strip(), what.strip(), how.strip()) if part)
    if tools:
        body += " using " + ", ".join(tools)
    text = body + "."
    if metric.strip():
        text += " " + metric.strip()
    return text

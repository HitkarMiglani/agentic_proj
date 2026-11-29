import re
from collections import Counter
from collections.abc import Mapping, Sequence
from decimal import Decimal

from engine.params import Params
from engine.taxonomy import Taxonomy, gazetteer_slugs
from engine.text import tokenize

_NUMBER = re.compile(
    r"(?<![\w.])(\d[\d,]*(?:\.\d+)?)(?:(ms|gb|mb|k|m|b|x|s)|\s?(%))?(?![a-z])", re.I
)
_SCALE = {"k": Decimal(1000), "m": Decimal(10**6), "b": Decimal(10**9)}
_ATS_SAFE = re.compile(r"^[\x20-\x7e]+$")


def numbers(text: str) -> Counter[str]:
    """Numeric facts with units normalised (1k == 1000); the multiset V1 compares."""
    found: Counter[str] = Counter()
    for raw, suffix, percent in _NUMBER.findall(text):
        value = Decimal(raw.replace(",", ""))
        unit = (suffix or "").lower()
        if unit in _SCALE:
            value *= _SCALE[unit]
            unit = ""
        found[f"{value.normalize():f}{unit}{percent}"] += 1
    return found


def v1_numbers(bullet: str, fact: str) -> bool:
    return numbers(bullet) == numbers(fact)


def _toolish(token: str, sentence_start: bool) -> bool:
    has_letter = any(c.isalpha() for c in token)
    mixed = any(c.isupper() for c in token[1:]) or any(c.isdigit() or c in "+#" for c in token)
    proper_noun = token[:1].isupper() and not sentence_start
    return has_letter and (mixed or proper_noun)


def v2_tools(
    bullet: str, fact: str, tagged_slugs: set[str], alias_to_slug: Mapping[str, str], min_ratio: int
) -> bool:
    """No tool outside the fact's vocabulary: gazetteer hits and tool-looking tokens."""
    allowed = tagged_slugs | gazetteer_slugs(fact, alias_to_slug, min_ratio)
    if not gazetteer_slugs(bullet, alias_to_slug, min_ratio) <= allowed:
        return False
    fact_tokens = set(tokenize(fact))
    words = bullet.split()
    for i, word in enumerate(words):
        starts_sentence = i == 0 or words[i - 1].endswith((".", "!", "?"))
        token = word.strip(".,;:()")
        if _toolish(token, starts_sentence) and token.lower() not in fact_tokens:
            return False
    return True


def v3_verb(bullet: str, fact_verb: str, taxonomy: Taxonomy) -> bool:
    first = bullet.split(maxsplit=1)[0].lower() if bullet.strip() else ""
    strength = taxonomy.verbs.get(first)
    return strength is not None and strength <= taxonomy.verbs.get(fact_verb.lower(), 0)


def v4_format(bullet: str, lines: int, params: Params) -> bool:
    return bool(_ATS_SAFE.match(bullet)) and len(bullet) <= lines * params.chars_per_line


def failed_validators(
    bullet: str,
    *,
    fact_text: str,
    fact_verb: str,
    tagged_slugs: set[str],
    lines: int,
    taxonomy: Taxonomy,
    params: Params,
) -> tuple[str, ...]:
    """F-18: names of failed validators (empty means the bullet is allowed)."""
    alias_to_slug = taxonomy.alias_to_slug
    checks = (
        ("V1", v1_numbers(bullet, fact_text)),
        ("V2", v2_tools(bullet, fact_text, tagged_slugs, alias_to_slug, params.alias_fuzzy_ratio)),
        ("V3", v3_verb(bullet, fact_verb, taxonomy)),
        ("V4", v4_format(bullet, lines, params)),
    )
    return tuple(name for name, ok in checks if not ok)


def choose_bullet(
    candidates: Sequence[str],
    passing: Sequence[bool],
    preferred_terms: Sequence[str],
    fallback: str,
) -> str:
    """F-19: best passing candidate by |preferred terms used| - 0.01 * length, else fallback."""
    scored = [
        (sum(term.lower() in c.lower() for term in preferred_terms) - 0.01 * len(c), -i, c)
        for i, (c, ok) in enumerate(zip(candidates, passing, strict=True))
        if ok
    ]
    return max(scored)[2] if scored else fallback

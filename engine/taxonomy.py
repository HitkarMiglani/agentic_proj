import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from rapidfuzz import fuzz, process

from engine.errors import InvalidFact


def normalize_term(term: str) -> str:
    return " ".join(term.lower().replace("_", " ").split())


@dataclass(frozen=True)
class SkillEntry:
    slug: str
    name: str
    group: str
    aliases: tuple[str, ...]


@dataclass(frozen=True)
class Taxonomy:
    skills: tuple[SkillEntry, ...]
    verbs: Mapping[str, int]
    family_group_order: Mapping[str, tuple[str, ...]]

    @property
    def alias_to_slug(self) -> dict[str, str]:
        mapping: dict[str, str] = {}
        for skill in self.skills:
            for alias in (skill.name, skill.slug, *skill.aliases):
                mapping.setdefault(normalize_term(alias), skill.slug)
        return mapping

    def group_of(self, slug: str) -> str:
        return next(s.group for s in self.skills if s.slug == slug)

    def name_of(self, slug: str) -> str:
        return next(s.name for s in self.skills if s.slug == slug)

    def verb_strength(self, verb: str) -> int:
        strength = self.verbs.get(verb.strip().lower())
        if strength is None:
            raise InvalidFact(f"'{verb}' is not an approved action verb")
        return strength


def canon(term: str, alias_to_slug: Mapping[str, str], min_ratio: int) -> str | None:
    """F-03: exact alias match, else the closest alias with ratio >= min_ratio."""
    normalized = normalize_term(term)
    if not normalized:
        return None
    if normalized in alias_to_slug:
        return alias_to_slug[normalized]
    aliases: Sequence[str] = sorted(alias_to_slug)
    match = process.extractOne(normalized, aliases, scorer=fuzz.ratio, score_cutoff=min_ratio)
    return alias_to_slug[match[0]] if match else None


def gazetteer_slugs(text: str, alias_to_slug: Mapping[str, str], min_ratio: int) -> set[str]:
    words = [w for w in re.findall(r"[A-Za-z0-9+#.]+", text) if w.strip(".")]
    words = [w.rstrip(".") for w in words]
    found: set[str] = set()
    for size in (3, 2, 1):
        for i in range(len(words) - size + 1):
            phrase = normalize_term(" ".join(words[i : i + size]))
            if phrase in alias_to_slug:
                found.add(alias_to_slug[phrase])
            elif size == 1 and len(phrase) >= 5:
                slug = canon(phrase, alias_to_slug, min_ratio)
                if slug:
                    found.add(slug)
    return found


def propose_slugs(
    tools: Sequence[str], text: str, alias_to_slug: Mapping[str, str], min_ratio: int
) -> tuple[set[str], list[str]]:
    """Skills a fact appears to use: resolved slugs and tool names that did not resolve."""
    resolved = gazetteer_slugs(text, alias_to_slug, min_ratio)
    unresolved: list[str] = []
    for tool in tools:
        slug = canon(tool, alias_to_slug, min_ratio)
        if slug:
            resolved.add(slug)
        else:
            unresolved.append(tool)
    return resolved, unresolved

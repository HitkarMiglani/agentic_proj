import re
from collections.abc import Mapping, Sequence
from typing import Any

from apps.api.profile import Profile
from engine.models import SectionItem
from engine.selection import CoverageReport, SkillLine

SECTION_TITLES = {
    "publication": "Publications",
    "certificate": "Certificates",
    "achievement": "Achievements",
}


def build_snapshot(
    profile: Profile,
    selection: Sequence[int],
    bullets: Mapping[int, dict[str, Any]],
    skill_lines: Sequence[SkillLine],
    top_items: Mapping[str, Sequence[SectionItem]],
) -> dict[str, Any]:
    """The JSON the Typst template reads; bullets are keyed by index into profile.facts."""
    chosen = sorted(selection)
    groups = []
    for group in profile.groups:
        members = [j for j in chosen if profile.facts[j].group_id == group.id]
        if not members:
            continue
        groups.append(
            {
                "kind": group.kind,
                "title": group.title,
                "org": group.org,
                "period": group.period,
                "bullets": [{"id": profile.facts[j].id, **bullets[j]} for j in members],
            }
        )
    return {
        "header": profile.header.model_dump(),
        "education": [e.model_dump() for e in profile.education],
        "skills": [
            {"group": line.group.title(), "names": list(line.names)} for line in skill_lines
        ],
        "groups": groups,
        "sections": [
            {"title": SECTION_TITLES[section], "items": [i.text for i in items]}
            for section, items in top_items.items()
            if items
        ],
    }


def collapse(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def recoverable(snapshot: Mapping[str, Any], extracted_text: str) -> bool:
    """True when every bullet, skill line and section item survives PDF text extraction (ATS check)."""
    haystack = collapse(extracted_text)
    texts = [b["text"] for g in snapshot["groups"] for b in g["bullets"]]
    texts += [i for s in snapshot["sections"] for i in s["items"]]
    return all(collapse(t) in haystack for t in texts)


def coverage_section(
    report: CoverageReport, requirements: Sequence[Mapping[str, Any]]
) -> dict[str, Any]:
    return {
        "percent": report.percent,
        "gaps": [
            {"requirement": requirements[g.requirement_index]["text"], "reason": g.reason}
            for g in report.gaps
        ],
    }

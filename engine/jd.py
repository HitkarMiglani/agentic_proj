from collections.abc import Mapping

from engine.models import ParsedJD, Requirement
from engine.taxonomy import canon, gazetteer_slugs


def resolve_requirement_skills(
    jd: ParsedJD, alias_to_slug: Mapping[str, str], id_by_slug: Mapping[str, int], min_ratio: int
) -> ParsedJD:
    """Maps each requirement to taxonomy skill ids using the LLM's skill names and its own text."""

    def resolve(requirement: Requirement) -> Requirement:
        slugs = gazetteer_slugs(requirement.text, alias_to_slug, min_ratio)
        for name in requirement.skills:
            slug = canon(name, alias_to_slug, min_ratio)
            if slug:
                slugs.add(slug)
        ids = tuple(sorted(id_by_slug[s] for s in slugs if s in id_by_slug))
        return requirement.model_copy(update={"skill_ids": ids})

    return jd.model_copy(update={"requirements": tuple(resolve(r) for r in jd.requirements)})

from pathlib import Path
from typing import Any

import yaml
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from apps.api.orm import Skill, SkillAlias
from engine.taxonomy import SkillEntry, Taxonomy

TAXONOMY_DIR = Path(__file__).resolve().parents[2] / "taxonomy"


def _read(directory: Path, name: str) -> Any:
    return yaml.safe_load((directory / name).read_text(encoding="utf-8"))


def load_taxonomy(directory: Path = TAXONOMY_DIR) -> Taxonomy:
    verbs = _read(directory, "verbs.yaml")["verbs"]
    families = _read(directory, "families.yaml")["families"]
    return Taxonomy(
        skills=tuple(
            SkillEntry(s["slug"], s["name"], s["group"], tuple(s["aliases"]))
            for s in _read(directory, "skills.yaml")["skills"]
        ),
        verbs={word: int(level) for level, words in verbs.items() for word in words},
        family_group_order={family: tuple(order) for family, order in families.items()},
    )


def sync_taxonomy(session: Session, taxonomy: Taxonomy) -> None:
    """Idempotent upsert of skills and aliases; entries removed from YAML are deleted."""
    for skill in taxonomy.skills:
        session.execute(
            insert(Skill)
            .values(slug=skill.slug, name=skill.name, skill_group=skill.group)
            .on_conflict_do_update(
                index_elements=[Skill.slug], set_={"name": skill.name, "skill_group": skill.group}
            )
        )
    skill_ids = {s.slug: s.id for s in session.scalars(select(Skill))}
    aliases = taxonomy.alias_to_slug
    for alias, slug in aliases.items():
        session.execute(
            insert(SkillAlias)
            .values(alias=alias, skill_id=skill_ids[slug])
            .on_conflict_do_update(
                index_elements=[SkillAlias.alias], set_={"skill_id": skill_ids[slug]}
            )
        )
    for stale in session.scalars(select(SkillAlias).where(SkillAlias.alias.not_in(list(aliases)))):
        session.delete(stale)
    slugs = [s.slug for s in taxonomy.skills]
    for stale_skill in session.scalars(select(Skill).where(Skill.slug.not_in(slugs))):
        session.delete(stale_skill)
    session.commit()

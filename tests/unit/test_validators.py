from hypothesis import given
from hypothesis import strategies as st

from engine.text import fact_text
from engine.validators import choose_bullet, failed_validators, numbers

FACT = "built an ingestion API with FastAPI and Redis. Cut p95 latency from 800ms to 320ms, 40% faster."


def check(bullet: str, taxonomy, params, tagged=frozenset({"fastapi", "redis"}), lines=2) -> tuple:
    return failed_validators(
        bullet,
        fact_text=FACT,
        fact_verb="built",
        tagged_slugs=set(tagged),
        lines=lines,
        taxonomy=taxonomy,
        params=params,
    )


def test_canonical_text_passes_every_validator(taxonomy, params) -> None:
    assert check(FACT, taxonomy, params, lines=3) == ()


def test_v1_rejects_invented_or_changed_numbers(taxonomy, params) -> None:
    bad = "Built an ingestion API with FastAPI and Redis. Cut p95 latency from 800ms to 320ms, 45% faster."
    assert "V1" in check(bad, taxonomy, params, lines=3)


def test_v1_normalises_units() -> None:
    assert numbers("saved 1k hours") == numbers("saved 1,000 hours")
    assert numbers("5 services") != numbers("5x faster")


def test_v2_rejects_tool_not_in_fact(taxonomy, params) -> None:
    assert "V2" in check(FACT.replace("Redis", "Kafka"), taxonomy, params, lines=3)
    assert "V2" in check(FACT + " Used Snowflake.", taxonomy, params, lines=3)


def test_v3_rejects_inflated_verb_and_unknown_verb(taxonomy, params) -> None:
    assert "V3" in check(FACT.replace("built", "Led", 1), taxonomy, params, lines=3)
    assert "V3" in check(FACT.replace("built", "Crafted", 1), taxonomy, params, lines=3)


def test_v4_rejects_non_ascii_and_overlong(taxonomy, params) -> None:
    assert "V4" in check("Built an API \u2705 with FastAPI and Redis.", taxonomy, params)
    assert "V4" in check(FACT + " Extra words padding the bullet.", taxonomy, params, lines=1)


def test_choose_prefers_jd_terms_then_shorter_and_falls_back() -> None:
    cands = ["Built a REST API.", "Built a REST API with FastAPI.", "Built API."]
    assert choose_bullet(cands, [True, True, True], ["FastAPI"], "fallback") == cands[1]
    assert choose_bullet(cands, [False, False, False], ["FastAPI"], "fallback") == "fallback"
    assert choose_bullet(["aa", "a"], [True, True], [], "fb") == "a"


@given(
    verb=st.sampled_from(["built", "led", "improved", "assisted"]),
    what=st.text(alphabet="abcdefg ", min_size=3, max_size=40).map(str.strip).filter(bool),
    tools=st.lists(
        st.sampled_from(["Python", "Redis", "Kafka", "Docker", "PostgreSQL"]),
        max_size=3,
        unique=True,
    ),
    metric=st.sampled_from(["", "Cut cost 30%.", "Served 2,000 users in 150ms."]),
)
def test_fallback_text_always_passes_v1_to_v4(taxonomy, params, verb, what, tools, metric) -> None:
    text = fact_text(verb, what, "", tools, metric)
    slugs = {taxonomy.alias_to_slug[t.lower()] for t in tools}
    assert (
        failed_validators(
            text[0].upper() + text[1:],
            fact_text=text,
            fact_verb=verb,
            tagged_slugs=slugs,
            lines=2,
            taxonomy=taxonomy,
            params=params,
        )
        == ()
    )

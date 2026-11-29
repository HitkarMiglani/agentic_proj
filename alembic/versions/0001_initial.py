from collections.abc import Sequence

from alembic import op

revision = "0001"
down_revision = None

SCOPED_TABLES: Sequence[str] = (
    "education",
    "groups",
    "facts",
    "fact_skills",
    "candidate_skills",
    "section_items",
    "jobs",
    "resumes",
)

UPGRADE = """
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE candidates (
    id serial PRIMARY KEY,
    subject text NOT NULL UNIQUE,
    name text NOT NULL DEFAULT '',
    email text NOT NULL DEFAULT '',
    phone text NOT NULL DEFAULT '',
    headline text NOT NULL DEFAULT '',
    location text NOT NULL DEFAULT '',
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE skills (
    id serial PRIMARY KEY,
    slug text NOT NULL UNIQUE,
    name text NOT NULL,
    skill_group text NOT NULL
);

CREATE TABLE skill_aliases (
    alias text PRIMARY KEY,
    skill_id integer NOT NULL REFERENCES skills(id) ON DELETE CASCADE
);

CREATE TABLE education (
    id serial PRIMARY KEY,
    candidate_id integer NOT NULL REFERENCES candidates(id) ON DELETE CASCADE,
    institution text NOT NULL,
    degree text NOT NULL,
    period text NOT NULL DEFAULT '',
    details text NOT NULL DEFAULT ''
);

CREATE TABLE groups (
    id serial PRIMARY KEY,
    candidate_id integer NOT NULL REFERENCES candidates(id) ON DELETE CASCADE,
    kind text NOT NULL CHECK (kind IN ('project', 'role')),
    title text NOT NULL,
    org text NOT NULL DEFAULT '',
    period text NOT NULL DEFAULT ''
);

CREATE TABLE facts (
    id serial PRIMARY KEY,
    candidate_id integer NOT NULL REFERENCES candidates(id) ON DELETE CASCADE,
    group_id integer NOT NULL REFERENCES groups(id) ON DELETE CASCADE,
    action_verb text NOT NULL,
    what text NOT NULL,
    how text NOT NULL DEFAULT '',
    tools text[] NOT NULL DEFAULT '{}',
    metric_text text NOT NULL DEFAULT '',
    canonical_text text NOT NULL,
    embedding vector(384),
    indexed boolean NOT NULL DEFAULT false
);
CREATE INDEX facts_embedding_hnsw ON facts USING hnsw (embedding vector_cosine_ops);

CREATE TABLE fact_skills (
    fact_id integer NOT NULL REFERENCES facts(id) ON DELETE CASCADE,
    skill_id integer NOT NULL REFERENCES skills(id) ON DELETE CASCADE,
    candidate_id integer NOT NULL REFERENCES candidates(id) ON DELETE CASCADE,
    confirmed boolean NOT NULL DEFAULT false,
    PRIMARY KEY (fact_id, skill_id)
);

CREATE TABLE candidate_skills (
    candidate_id integer NOT NULL REFERENCES candidates(id) ON DELETE CASCADE,
    skill_id integer NOT NULL REFERENCES skills(id) ON DELETE CASCADE,
    PRIMARY KEY (candidate_id, skill_id)
);

CREATE TABLE section_items (
    id serial PRIMARY KEY,
    candidate_id integer NOT NULL REFERENCES candidates(id) ON DELETE CASCADE,
    section text NOT NULL CHECK (section IN ('publication', 'certificate', 'achievement')),
    text text NOT NULL,
    embedding vector(384),
    indexed boolean NOT NULL DEFAULT false
);
CREATE INDEX section_items_embedding_hnsw ON section_items USING hnsw (embedding vector_cosine_ops);

CREATE TABLE jobs (
    id serial PRIMARY KEY,
    candidate_id integer NOT NULL REFERENCES candidates(id) ON DELETE CASCADE,
    raw_text text NOT NULL,
    family text NOT NULL,
    seniority text NOT NULL,
    parsed jsonb NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE resumes (
    id serial PRIMARY KEY,
    candidate_id integer NOT NULL REFERENCES candidates(id) ON DELETE CASCADE,
    job_id integer NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
    version integer NOT NULL,
    snapshot jsonb NOT NULL,
    pdf bytea NOT NULL,
    coverage double precision NOT NULL,
    params jsonb NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (job_id, version)
);
"""

RLS_POLICY = """
ALTER TABLE {table} ENABLE ROW LEVEL SECURITY;
ALTER TABLE {table} FORCE ROW LEVEL SECURITY;
CREATE POLICY {table}_owner ON {table}
    USING (candidate_id = nullif(current_setting('app.candidate_id', true), '')::integer)
    WITH CHECK (candidate_id = nullif(current_setting('app.candidate_id', true), '')::integer);
"""


def upgrade() -> None:
    op.execute(UPGRADE)
    for table in SCOPED_TABLES:
        op.execute(RLS_POLICY.format(table=table))


def downgrade() -> None:
    op.execute(
        "DROP TABLE IF EXISTS resumes, jobs, section_items, candidate_skills, fact_skills, "
        "facts, groups, education, skill_aliases, skills, candidates CASCADE"
    )

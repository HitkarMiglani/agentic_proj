from alembic import op

revision = "0002"
down_revision = "0001"


def upgrade() -> None:
    op.execute(
        "ALTER TABLE candidates ADD COLUMN login_email text UNIQUE, ADD COLUMN password_hash text"
    )


def downgrade() -> None:
    op.execute("ALTER TABLE candidates DROP COLUMN password_hash, DROP COLUMN login_email")

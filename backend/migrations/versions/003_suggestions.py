"""Saran pribadi pemain dan antrean moderasi admin."""

from alembic import op

revision = "003"
down_revision = "002"


def upgrade():
    op.execute("""CREATE TABLE suggestions (
        id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        author text NOT NULL,
        nickname text NOT NULL,
        message text NOT NULL CHECK (char_length(message) BETWEEN 1 AND 1000),
        created_at timestamptz NOT NULL DEFAULT now(),
        favorite boolean NOT NULL DEFAULT false,
        completed boolean NOT NULL DEFAULT false,
        is_delete boolean NOT NULL DEFAULT false
    )""")
    op.execute("CREATE INDEX suggestions_author ON suggestions(author, id DESC)")
    op.execute(
        "CREATE INDEX suggestions_queue ON suggestions(completed, id DESC) WHERE NOT is_delete"
    )


def downgrade():
    op.drop_table("suggestions")

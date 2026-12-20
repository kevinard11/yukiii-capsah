from alembic import op

revision = "001"
down_revision = None


def upgrade():
    op.execute("""CREATE TABLE rooms (
      code text PRIMARY KEY, members jsonb NOT NULL, state jsonb NOT NULL,
      updated_at timestamptz NOT NULL DEFAULT now()
    )""")
    op.execute("CREATE INDEX rooms_members ON rooms USING gin(members)")


def downgrade():
    op.drop_table("rooms")

"""Grup privat dengan persetujuan pemilik dan skor per anggota."""

from alembic import op

revision = "002"
down_revision = "001"


def upgrade():
    op.execute("""CREATE TABLE clubs (
        code text PRIMARY KEY, title text NOT NULL, owner_id text NOT NULL
    )""")
    op.execute("""CREATE TABLE club_members (
        club text REFERENCES clubs ON DELETE CASCADE,
        account text NOT NULL, nickname text NOT NULL,
        ticket text UNIQUE NOT NULL, approved boolean NOT NULL DEFAULT false,
        score integer NOT NULL DEFAULT 0, PRIMARY KEY(club,account)
    )""")
    op.execute("CREATE INDEX club_accounts ON club_members(account)")


def downgrade():
    op.drop_table("club_members")
    op.drop_table("clubs")

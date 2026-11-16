"""Raise player caps and leaderboard size for large events."""

from alembic import op

revision = "009_raise_event_player_capacity"
down_revision = "008_remove_event_admin_role"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        "UPDATE events SET max_participants = 1000 "
        "WHERE max_participants IS NOT NULL AND max_participants < 1000"
    )
    op.execute(
        "UPDATE event_settings SET leaderboard_size = 100 "
        "WHERE leaderboard_size < 100"
    )
    op.execute(
        "UPDATE event_settings SET max_selfies_per_participant = 50 "
        "WHERE max_selfies_per_participant < 50"
    )


def downgrade() -> None:
    pass

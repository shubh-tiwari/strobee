"""add task.assignee (founder → team delegation)

Revision ID: a7e2c4b9f0d1
Revises: d4c1f7a9b2e0
Create Date: 2026-08-08 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'a7e2c4b9f0d1'
down_revision: Union[str, Sequence[str], None] = 'd4c1f7a9b2e0'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add the nullable assignee column — the employee a founder task is delegated to."""
    op.add_column('tasks', sa.Column('assignee', sa.String(length=50), nullable=True))


def downgrade() -> None:
    op.drop_column('tasks', 'assignee')

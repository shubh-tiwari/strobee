"""migrate starter plan to pro

Revision ID: 5d989e1f1cd9
Revises: f2f91509f16b
Create Date: 2026-04-13 23:12:52.248753

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '5d989e1f1cd9'
down_revision: Union[str, Sequence[str], None] = 'f2f91509f16b'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """
    Data migration: any brands currently on the deprecated 'starter' plan get
    upgraded to 'pro' as a good-will move (starter's value prop was weak —
    better to hand them the upgrade than let them hit a dead plan code).
    """
    op.execute("UPDATE brands SET plan = 'pro' WHERE plan = 'starter'")


def downgrade() -> None:
    """
    Irreversible: once upgraded, we don't know which brands were originally
    on 'starter' vs already on 'pro'. Log a warning rather than silently
    misclassify everyone as 'starter'.
    """
    raise NotImplementedError(
        "Cannot safely reverse this migration — the original 'starter' vs 'pro' "
        "distinction is lost after the UPDATE. Restore from a DB backup if needed."
    )

"""add direccion_taller

Revision ID: a8260fc99e1d
Revises: 
Create Date: 2026-04-08 12:17:03.567003

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'a8260fc99e1d'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    op.add_column(
        'talleres',
        sa.Column('direccion_taller', sa.String(length=255), nullable=True)
    )
def downgrade() -> None:
    op.drop_column('talleres', 'direccion_taller')
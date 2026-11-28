"""Add optional contact and birth date fields to clients table.

Revision ID: 0001_client_optional_fields
Revises:
Create Date: 2026-11-27 21:10:00

Migration additive sans perte de données : vérifie que la table clients existe
et ajoute uniquement les colonnes manquantes.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0001_client_optional_fields"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

NOUVELLES_COLONNES: tuple[tuple[str, sa.types.TypeEngine], ...] = (
    ("email", sa.String(length=255)),
    ("telephone", sa.String(length=30)),
    ("adresse", sa.String(length=255)),
    ("date_naissance", sa.Date()),
)


def upgrade() -> None:
    bind = op.get_bind()
    inspecteur = sa.inspect(bind)

    if not inspecteur.has_table("clients"):
        raise RuntimeError(
            "La table 'clients' est introuvable. Initialisez d'abord le schéma avec 'python -m scripts.init_db'."
        )

    colonnes_existantes = {col["name"] for col in inspecteur.get_columns("clients")}
    for nom_colonne, type_colonne in NOUVELLES_COLONNES:
        if nom_colonne not in colonnes_existantes:
            op.add_column("clients", sa.Column(nom_colonne, type_colonne, nullable=True))


def downgrade() -> None:
    bind = op.get_bind()
    inspecteur = sa.inspect(bind)

    if not inspecteur.has_table("clients"):
        return

    colonnes_existantes = {col["name"] for col in inspecteur.get_columns("clients")}
    for nom_colonne, _ in reversed(NOUVELLES_COLONNES):
        if nom_colonne in colonnes_existantes:
            op.drop_column("clients", nom_colonne)

from datetime import date, datetime, timezone
from decimal import Decimal

from pydantic import field_validator

from app.schemas.base import SchemaBase


def _normaliser_utc(valeur: datetime) -> datetime:
    if valeur.tzinfo is None:
        return valeur.replace(tzinfo=timezone.utc)
    return valeur.astimezone(timezone.utc)


class ClientInfoRapport(SchemaBase):
    id: int
    nom: str
    prenom: str
    email: str | None = None
    telephone: str | None = None
    adresse: str | None = None
    date_naissance: date | None = None


class CompteRapport(SchemaBase):
    id: int
    numero: str
    type_compte: str
    solde: Decimal
    decouvert_autorise: Decimal


class FicheClientRapport(SchemaBase):
    banque: str
    date_generation: datetime
    devise: str = "DA"
    client: ClientInfoRapport
    nombre_comptes: int
    solde_total: Decimal
    comptes: list[CompteRapport]

    @field_validator("date_generation", mode="after")
    @classmethod
    def en_utc(cls, valeur: datetime) -> datetime:
        return _normaliser_utc(valeur)


class CompteReleveInfo(SchemaBase):
    id: int
    numero: str
    type_compte: str
    solde_actuel: Decimal
    decouvert_autorise: Decimal


class ResumeReleve(SchemaBase):
    solde_ouverture: Decimal
    total_depots: Decimal
    total_virements_recus: Decimal
    total_credits: Decimal
    total_retraits: Decimal
    total_virements_emis: Decimal
    total_debits: Decimal
    solde_cloture: Decimal
    nombre_operations: int


class LigneReleve(SchemaBase):
    id: int
    reference: str
    date_operation: datetime
    type_operation: str
    libelle: str
    debit: Decimal | None = None
    credit: Decimal | None = None
    solde_apres: Decimal

    @field_validator("date_operation", mode="after")
    @classmethod
    def en_utc(cls, valeur: datetime) -> datetime:
        return _normaliser_utc(valeur)


class ReleveCompteRapport(SchemaBase):
    banque: str
    date_generation: datetime
    fuseau_horaire: str = "Africa/Algiers"
    devise: str = "DA"
    date_debut: date
    date_fin: date
    titulaire: ClientInfoRapport
    compte: CompteReleveInfo
    resume: ResumeReleve
    operations: list[LigneReleve]

    @field_validator("date_generation", mode="after")
    @classmethod
    def en_utc(cls, valeur: datetime) -> datetime:
        return _normaliser_utc(valeur)

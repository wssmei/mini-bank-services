from datetime import date, datetime
import re
from typing import Annotated, Any
from zoneinfo import ZoneInfo

from pydantic import EmailStr, Field, StringConstraints, field_validator, model_validator

from app.schemas.base import SchemaBase, TexteNom
from app.schemas.compte import CompteRead

FUSEAU_LOCAL = ZoneInfo("Africa/Algiers")
MOTIF_TELEPHONE = re.compile(r"^[+\d][\d\s().-]{5,29}$")
MOTIF_DATE_ISO = re.compile(r"^\d{4}-\d{2}-\d{2}$")

CHAMPS_OBLIGATOIRES_CLIENT = frozenset({"nom", "prenom"})

TexteEmail = Annotated[EmailStr, StringConstraints(max_length=255)]
TexteAdresse = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)]


def _vide_vers_none(valeur: Any) -> Any:
    if isinstance(valeur, str):
        nettoye = valeur.strip()
        return None if nettoye == "" else nettoye
    return valeur


def _valider_telephone(valeur: str | None) -> str | None:
    if valeur is None:
        return None
    if len(valeur) > 30 or not MOTIF_TELEPHONE.match(valeur):
        raise ValueError(
            "Le numéro de téléphone doit contenir entre 6 et 30 caractères valides (chiffres, espaces, +, -, parenthèses)."
        )
    if sum(1 for c in valeur if c.isdigit()) < 6:
        raise ValueError("Le numéro de téléphone doit contenir au moins 6 chiffres.")
    return valeur


def _verifier_date_seule(valeur: Any) -> Any:
    valeur = _vide_vers_none(valeur)
    if valeur is None:
        return None
    if isinstance(valeur, datetime):
        raise ValueError("La date de naissance doit être une date sans heure (AAAA-MM-JJ).")
    if isinstance(valeur, str) and not MOTIF_DATE_ISO.match(valeur):
        raise ValueError("La date de naissance doit être au format AAAA-MM-JJ.")
    return valeur


def _valider_date_naissance(valeur: date | None) -> date | None:
    if valeur is None:
        return None
    aujourd_hui = datetime.now(FUSEAU_LOCAL).date()
    if valeur > aujourd_hui:
        raise ValueError("La date de naissance ne peut pas être dans le futur.")
    return valeur


class _ClientChampsOptionnels(SchemaBase):
    email: TexteEmail | None = None
    telephone: str | None = None
    adresse: TexteAdresse | None = None
    date_naissance: date | None = None

    @field_validator("email", "telephone", "adresse", mode="before")
    @classmethod
    def nettoyer_texte_optionnel(cls, valeur: Any) -> Any:
        return _vide_vers_none(valeur)

    @field_validator("date_naissance", mode="before")
    @classmethod
    def verifier_format_date_naissance(cls, valeur: Any) -> Any:
        return _verifier_date_seule(valeur)

    @field_validator("telephone", mode="after")
    @classmethod
    def valider_telephone(cls, valeur: str | None) -> str | None:
        return _valider_telephone(valeur)

    @field_validator("date_naissance", mode="after")
    @classmethod
    def valider_date_naissance_passee(cls, valeur: date | None) -> date | None:
        return _valider_date_naissance(valeur)


class ClientCreate(_ClientChampsOptionnels):
    nom: TexteNom
    prenom: TexteNom


class ClientUpdate(_ClientChampsOptionnels):
    """Modification partielle : au moins un champ, et aucun champ obligatoire mis à null."""

    nom: TexteNom | None = None
    prenom: TexteNom | None = None

    @model_validator(mode="after")
    def valider_modifications(self):
        if not self.model_fields_set:
            raise ValueError("Indiquez au moins un champ à modifier.")
        for champ in self.model_fields_set:
            if champ in CHAMPS_OBLIGATOIRES_CLIENT and getattr(self, champ) is None:
                raise ValueError("Un champ obligatoire ne peut pas être vide.")
        return self


class ClientRead(SchemaBase):
    id: int
    nom: str
    prenom: str
    email: str | None = None
    telephone: str | None = None
    adresse: str | None = None
    date_naissance: date | None = None


class ClientDetail(ClientRead):
    """Fiche client : coordonnées et liste des comptes (fiche, phase 3.3)."""

    comptes: list[CompteRead] = Field(default_factory=list)

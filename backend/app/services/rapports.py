"""Services de préparation des rapports (Fiche Client et Relevé de Compte).

Lecture seule : aucune modification en base, aucun verrou, aucun commit.
Tous les calculs monétaires utilisent exclusivement Decimal.
"""

from datetime import date, datetime, timezone
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import PeriodeInvalideError
from app.models.domain import CompteBancaire, CompteCourant, Transaction, TypeOperation
from app.schemas.rapport import (
    ClientInfoRapport,
    CompteRapport,
    CompteReleveInfo,
    FicheClientRapport,
    LigneReleve,
    ReleveCompteRapport,
    ResumeReleve,
)
from app.services.clients import obtenirClient
from app.services.comptes import consulterCompte
from app.services.historique import bornesUtc
from app.services.operations import CENT, calculerSolde

ZERO = Decimal("0.00")
DEVISE = "DA"

DECOUVERT_PAR_TYPE: dict[str, Decimal] = {
    "COURANT": CompteCourant.DECOUVERT_MAX,
    "EPARGNE": ZERO,
}

LIBELLES_OPERATION: dict[str, str] = {
    TypeOperation.DEPOT: "Dépôt",
    TypeOperation.RETRAIT: "Retrait",
    TypeOperation.VIREMENT_DEBIT: "Virement émis",
    TypeOperation.VIREMENT_CREDIT: "Virement reçu",
}


def _decouvert_pour(type_compte: str) -> Decimal:
    return DECOUVERT_PAR_TYPE.get(type_compte, ZERO).quantize(CENT)


def _info_client(client) -> ClientInfoRapport:
    return ClientInfoRapport(
        id=client.id,
        nom=client.nom,
        prenom=client.prenom,
        email=client.email,
        telephone=client.telephone,
        adresse=client.adresse,
        date_naissance=client.date_naissance,
    )


def construireFicheClient(session: Session, client_id: int) -> FicheClientRapport:
    """Construit le rapport structuré de la fiche client (lecture seule)."""
    client = obtenirClient(session, client_id)
    stmt = (
        select(CompteBancaire)
        .where(CompteBancaire.client_id == client_id)
        .order_by(CompteBancaire.numero.asc(), CompteBancaire.id.asc())
    )
    comptes = list(session.scalars(stmt))

    lignes_comptes = [
        CompteRapport(
            id=compte.id,
            numero=compte.numero,
            type_compte=compte.type_compte,
            solde=Decimal(compte.solde).quantize(CENT),
            decouvert_autorise=_decouvert_pour(compte.type_compte),
        )
        for compte in comptes
    ]
    solde_total = sum((c.solde for c in lignes_comptes), ZERO).quantize(CENT)

    return FicheClientRapport(
        banque=settings.APP_NAME,
        date_generation=datetime.now(timezone.utc),
        devise=DEVISE,
        client=_info_client(client),
        nombre_comptes=len(lignes_comptes),
        solde_total=solde_total,
        comptes=lignes_comptes,
    )


def construireReleveCompte(
    session: Session,
    compte_id: int,
    date_debut: date,
    date_fin: date,
) -> ReleveCompteRapport:
    """Construit un relevé de compte chronologique avec soldes d'ouverture et de clôture.

    - Solde d'ouverture : calculé en Decimal à partir de toutes les opérations
      antérieures à date_debut (heure d'Algérie).
    - Opérations de la période : triées chronologiquement par (date_operation, id).
    - Chaque solde après opération est calculé séquentiellement depuis solde_ouverture.
    """
    compte = consulterCompte(session, compte_id)
    if date_debut > date_fin:
        raise PeriodeInvalideError(
            "La date de début doit être antérieure ou égale à la date de fin."
        )

    debut_utc, fin_utc = bornesUtc(date_debut, date_fin)

    stmt_avant = select(Transaction).where(Transaction.compte_id == compte_id)
    if debut_utc is not None:
        stmt_avant = stmt_avant.where(Transaction.date_operation < debut_utc)
    stmt_avant = stmt_avant.order_by(Transaction.date_operation.asc(), Transaction.id.asc())
    operations_avant = list(session.scalars(stmt_avant))
    solde_ouverture = calculerSolde(ZERO, operations_avant).quantize(CENT)

    stmt_periode = select(Transaction).where(Transaction.compte_id == compte_id)
    if debut_utc is not None:
        stmt_periode = stmt_periode.where(Transaction.date_operation >= debut_utc)
    if fin_utc is not None:
        stmt_periode = stmt_periode.where(Transaction.date_operation < fin_utc)
    stmt_periode = stmt_periode.order_by(Transaction.date_operation.asc(), Transaction.id.asc())
    operations_periode = list(session.scalars(stmt_periode))

    total_depots = ZERO
    total_virements_recus = ZERO
    total_retraits = ZERO
    total_virements_emis = ZERO
    solde_courant = solde_ouverture
    lignes: list[LigneReleve] = []

    for tx in operations_periode:
        montant = Decimal(tx.montant).quantize(CENT)
        debit: Decimal | None = None
        credit: Decimal | None = None

        if tx.type_operation == TypeOperation.DEPOT:
            total_depots += montant
            credit = montant
            solde_courant += montant
        elif tx.type_operation == TypeOperation.VIREMENT_CREDIT:
            total_virements_recus += montant
            credit = montant
            solde_courant += montant
        elif tx.type_operation == TypeOperation.RETRAIT:
            total_retraits += montant
            debit = montant
            solde_courant -= montant
        elif tx.type_operation == TypeOperation.VIREMENT_DEBIT:
            total_virements_emis += montant
            debit = montant
            solde_courant -= montant

        solde_courant = solde_courant.quantize(CENT)
        lignes.append(
            LigneReleve(
                id=tx.id,
                reference=f"#{tx.id}",
                date_operation=tx.date_operation,
                type_operation=str(tx.type_operation),
                libelle=LIBELLES_OPERATION.get(tx.type_operation, str(tx.type_operation)),
                debit=debit,
                credit=credit,
                solde_apres=solde_courant,
            )
        )

    total_credits = (total_depots + total_virements_recus).quantize(CENT)
    total_debits = (total_retraits + total_virements_emis).quantize(CENT)
    solde_cloture = (solde_ouverture + total_credits - total_debits).quantize(CENT)

    return ReleveCompteRapport(
        banque=settings.APP_NAME,
        date_generation=datetime.now(timezone.utc),
        fuseau_horaire="Africa/Algiers",
        devise=DEVISE,
        date_debut=date_debut,
        date_fin=date_fin,
        titulaire=_info_client(compte.client),
        compte=CompteReleveInfo(
            id=compte.id,
            numero=compte.numero,
            type_compte=compte.type_compte,
            solde_actuel=Decimal(compte.solde).quantize(CENT),
            decouvert_autorise=_decouvert_pour(compte.type_compte),
        ),
        resume=ResumeReleve(
            solde_ouverture=solde_ouverture,
            total_depots=total_depots.quantize(CENT),
            total_virements_recus=total_virements_recus.quantize(CENT),
            total_credits=total_credits,
            total_retraits=total_retraits.quantize(CENT),
            total_virements_emis=total_virements_emis.quantize(CENT),
            total_debits=total_debits,
            solde_cloture=solde_cloture,
            nombre_operations=len(lignes),
        ),
        operations=lignes,
    )

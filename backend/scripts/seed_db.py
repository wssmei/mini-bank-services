"""Script explicite de peuplement de données de démonstration pour BankServices.

Usage (depuis le dossier backend, avec .venv activé et .env configuré) :
    python -m scripts.seed_db
    python -m scripts.seed_db --reset --confirm-reset bankservices

- Ne s'exécute jamais automatiquement au démarrage de l'application.
- Idempotent : n'ajoute pas de doublons si le jeu de démonstration existe déjà.
- Transactionnel et atomique : suppression, réinitialisation des séquences, insertion
  complète et vérification des soldes s'exécutent dans UNE seule transaction SQL
  avant le commit final ; toute erreur entraîne un rollback complet.
"""

import argparse
from datetime import date, datetime, timezone
from decimal import Decimal
import sys
from zoneinfo import ZoneInfo

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

import app.models.domain  # noqa: F401
from app.db.session import SessionLocal, engine
from app.models.domain import Client, CompteBancaire, Transaction, TypeOperation
from app.services.comptes import CLASSES_PAR_TYPE
from app.services.operations import (
    CENT,
    calculerSolde,
    effectuerDepot,
    effectuerRetrait,
    effectuerVirement,
)

FUSEAU_ALGER = ZoneInfo("Africa/Algiers")
ZERO = Decimal("0.00")


def _utc(annee: int, mois: int, jour: int, heure: int, minute: int) -> datetime:
    return datetime(annee, mois, jour, heure, minute, 0, tzinfo=FUSEAU_ALGER).astimezone(timezone.utc)


CLIENTS_DEMO: tuple[dict, ...] = (
    {
        "cle": "denia",
        "nom": "Bedoui",
        "prenom": "Denia",
        "email": "denia.bedoui@example.dz",
        "telephone": "+213 550 42 18 05",
        "adresse": "18 Rue Larbi Ben M'hidi, Alger",
        "date_naissance": date(2003, 4, 14),
    },
    {
        "cle": "douaa",
        "nom": "Fatmi",
        "prenom": "Douaa",
        "email": "douaa.fatmi@example.dz",
        "telephone": "+213 661 35 74 12",
        "adresse": "42 Boulevard de l'ALN, Oran",
        "date_naissance": date(2003, 9, 22),
    },
    {
        "cle": "khaldia",
        "nom": "Daif",
        "prenom": "Khaldia",
        "email": "khaldia.daif@example.dz",
        "telephone": "+213 770 89 15 30",
        "adresse": "7 Cité Zighoud Youcef, Constantine",
        "date_naissance": date(2002, 11, 8),
    },
    {
        "cle": "karim",
        "nom": "Mansouri",
        "prenom": "Karim",
        "email": "karim.mansouri@example.dz",
        "telephone": "+213 552 63 90 44",
        "adresse": "25 Rue Abane Ramdane, Béjaïa",
        "date_naissance": date(1989, 2, 17),
    },
    {
        "cle": "lina",
        "nom": "Boudiaf",
        "prenom": "Lina",
        "email": "lina.boudiaf@example.dz",
        "telephone": "+213 664 19 28 77",
        "adresse": "11 Avenue de l'Indépendance, Tlemcen",
        "date_naissance": date(1995, 7, 3),
    },
    {
        "cle": "mehdi",
        "nom": "Zeroual",
        "prenom": "Mehdi",
        "email": "mehdi.zeroual@example.dz",
        "telephone": "+213 772 51 06 83",
        "adresse": "5 Rue Didouche Mourad, Annaba",
        "date_naissance": date(1991, 12, 29),
    },
    {
        "cle": "nabil",
        "nom": "Hamidi",
        "prenom": "Nabil",
        "email": "nabil.hamidi@example.dz",
        "telephone": "+213 558 14 27 90",
        "adresse": None,
        "date_naissance": None,
    },
)

COMPTES_DEMO: tuple[dict, ...] = (
    {"numero": "CRT-2026-001", "client": "denia", "type_compte": "COURANT"},
    {"numero": "EPG-2026-002", "client": "denia", "type_compte": "EPARGNE"},
    {"numero": "CRT-2026-003", "client": "douaa", "type_compte": "COURANT"},
    {"numero": "EPG-2026-004", "client": "douaa", "type_compte": "EPARGNE"},
    {"numero": "CRT-2026-005", "client": "khaldia", "type_compte": "COURANT"},
    {"numero": "CRT-2026-006", "client": "karim", "type_compte": "COURANT"},
    {"numero": "EPG-2026-007", "client": "lina", "type_compte": "EPARGNE"},
    {"numero": "CRT-2026-008", "client": "lina", "type_compte": "COURANT"},
    {"numero": "EPG-2026-009", "client": "mehdi", "type_compte": "EPARGNE"},
    {"numero": "CRT-2026-010", "client": "nabil", "type_compte": "COURANT"},
)

# Séquence chronologique stricte : chaque retrait et virement respecte les règles à son instant.
OPERATIONS_DEMO: tuple[tuple, ...] = (
    ("DEPOT", "CRT-2026-001", "30000.00", _utc(2026, 7, 5, 9, 30)),
    ("DEPOT", "CRT-2026-003", "28500.50", _utc(2026, 7, 12, 14, 15)),
    ("DEPOT", "EPG-2026-004", "50000.00", _utc(2026, 7, 18, 11, 0)),
    ("DEPOT", "CRT-2026-005", "12000.00", _utc(2026, 8, 3, 10, 20)),
    ("VIREMENT", "CRT-2026-001", "EPG-2026-002", "10000.00", _utc(2026, 8, 14, 16, 40)),
    ("DEPOT", "CRT-2026-006", "35000.00", _utc(2026, 8, 25, 13, 10)),
    ("DEPOT", "EPG-2026-002", "85000.00", _utc(2026, 9, 2, 9, 45)),
    ("DEPOT", "EPG-2026-007", "45000.00", _utc(2026, 9, 10, 15, 30)),
    ("VIREMENT", "CRT-2026-003", "CRT-2026-005", "3500.00", _utc(2026, 9, 19, 10, 5)),
    ("RETRAIT", "CRT-2026-001", "5250.00", _utc(2026, 9, 27, 12, 15)),
    ("DEPOT", "EPG-2026-009", "50000.00", _utc(2026, 10, 4, 8, 50)),
    ("RETRAIT", "CRT-2026-005", "9500.00", _utc(2026, 10, 11, 17, 0)),
    ("DEPOT", "CRT-2026-001", "10000.00", _utc(2026, 10, 18, 11, 30)),
    ("RETRAIT", "EPG-2026-007", "8000.00", _utc(2026, 10, 25, 14, 20)),
    ("RETRAIT", "CRT-2026-003", "6800.00", _utc(2026, 11, 2, 10, 15)),
    ("RETRAIT", "CRT-2026-006", "3600.00", _utc(2026, 11, 6, 16, 5)),
    ("DEPOT", "CRT-2026-008", "4500.00", _utc(2026, 11, 10, 9, 40)),
    ("RETRAIT", "CRT-2026-005", "7250.00", _utc(2026, 11, 14, 13, 55)),
    ("DEPOT", "EPG-2026-004", "12500.00", _utc(2026, 11, 18, 15, 10)),
    ("VIREMENT", "CRT-2026-001", "EPG-2026-009", "4000.00", _utc(2026, 11, 22, 11, 25)),
    ("DEPOT", "CRT-2026-001", "4000.00", _utc(2026, 11, 25, 14, 30)),
)

NOMBRE_CLIENTS_ATTENDU = len(CLIENTS_DEMO)
NOMBRE_COMPTES_ATTENDU = len(COMPTES_DEMO)
NOMBRE_TRANSACTIONS_ATTENDU = sum(2 if op[0] == "VIREMENT" else 1 for op in OPERATIONS_DEMO)


def verifier_coherence_donnees(session: Session) -> None:
    """Vérifie avant commit les comptages finaux, relations, virements et soldes."""
    nb_clients = session.scalar(select(func.count(Client.id))) or 0
    comptes = list(session.scalars(select(CompteBancaire).order_by(CompteBancaire.id)))
    nb_tx_total = session.scalar(select(func.count(Transaction.id))) or 0

    if nb_clients != NOMBRE_CLIENTS_ATTENDU:
        raise RuntimeError(f"Nombre de clients incohérent : {nb_clients} != {NOMBRE_CLIENTS_ATTENDU}")
    if len(comptes) != NOMBRE_COMPTES_ATTENDU:
        raise RuntimeError(f"Nombre de comptes incohérent : {len(comptes)} != {NOMBRE_COMPTES_ATTENDU}")
    if nb_tx_total != NOMBRE_TRANSACTIONS_ATTENDU:
        raise RuntimeError(
            f"Nombre de transactions incohérent : {nb_tx_total} != {NOMBRE_TRANSACTIONS_ATTENDU}"
        )

    total_depots = ZERO
    total_retraits = ZERO
    total_virements_debit = ZERO
    total_virements_credit = ZERO
    somme_soldes = ZERO

    for compte in comptes:
        if compte.client is None:
            raise RuntimeError(f"Compte orphelin détecté : {compte.numero}")
        txs = list(
            session.scalars(
                select(Transaction)
                .where(Transaction.compte_id == compte.id)
                .order_by(Transaction.date_operation.asc(), Transaction.id.asc())
            )
        )
        recalcule = calculerSolde(ZERO, txs).quantize(CENT)
        if recalcule != compte.solde:
            raise RuntimeError(
                f"Incohérence de solde sur {compte.numero} : stocké={compte.solde}, calculé={recalcule}"
            )
        somme_soldes += compte.solde
        for tx in txs:
            if tx.type_operation == TypeOperation.DEPOT:
                total_depots += tx.montant
            elif tx.type_operation == TypeOperation.RETRAIT:
                total_retraits += tx.montant
            elif tx.type_operation == TypeOperation.VIREMENT_DEBIT:
                total_virements_debit += tx.montant
            elif tx.type_operation == TypeOperation.VIREMENT_CREDIT:
                total_virements_credit += tx.montant

    if total_virements_debit != total_virements_credit:
        raise RuntimeError(
            f"Déséquilibre des virements : débits={total_virements_debit}, crédits={total_virements_credit}"
        )
    if (total_depots - total_retraits).quantize(CENT) != somme_soldes.quantize(CENT):
        raise RuntimeError(
            f"Écart bilan global : dépôts-retraits={total_depots - total_retraits}, soldes={somme_soldes}"
        )


def _supprimer_donnees_existantes(session: Session) -> tuple[int, int, int]:
    """Supprime les enregistrements existants dans la transaction courante (sans commit)."""
    nb_tx = session.query(Transaction).delete(synchronize_session=False)
    nb_comptes = session.query(CompteBancaire).delete(synchronize_session=False)
    nb_clients = session.query(Client).delete(synchronize_session=False)
    session.flush()
    session.expire_all()

    if session.bind and session.bind.dialect.name == "postgresql":
        for table in ("transactions", "comptes", "clients"):
            session.execute(
                text("SELECT setval(pg_get_serial_sequence(:tbl, 'id'), 1, false)"),
                {"tbl": table},
            )
    return nb_clients, nb_comptes, nb_tx


def _restaurer_sequences_postgresql(session: Session) -> None:
    """Rétablit les séquences PostgreSQL sur le MAX(id) existant après un rollback."""
    if not session.bind or session.bind.dialect.name != "postgresql":
        return
    try:
        for table in ("transactions", "comptes", "clients"):
            session.execute(
                text(
                    f"SELECT setval(pg_get_serial_sequence('{table}', 'id'), "
                    f"COALESCE((SELECT MAX(id) FROM {table}), 1), "
                    f"(SELECT MAX(id) IS NOT NULL FROM {table}))"
                )
            )
        session.commit()
    except Exception:
        session.rollback()


def seed_demo_data(session: Session, *, reset: bool = False) -> dict:
    """Insère le jeu de démonstration dans UNE seule transaction SQL atomique."""
    numeros_demo = {c["numero"] for c in COMPTES_DEMO}
    numeros_existants = set(session.scalars(select(CompteBancaire.numero)))

    if not reset:
        if numeros_demo.issubset(numeros_existants):
            return {
                "statut": "deja_present",
                "clients_crees": 0,
                "comptes_crees": 0,
                "transactions_creees": 0,
                "supprimes": {"clients": 0, "comptes": 0, "transactions": 0},
            }
        nb_clients_existants = session.scalar(select(func.count(Client.id))) or 0
        nb_comptes_existants = session.scalar(select(func.count(CompteBancaire.id))) or 0
        if nb_clients_existants > 0 or nb_comptes_existants > 0:
            raise RuntimeError(
                "La base contient déjà des données de développement "
                f"({nb_clients_existants} client(s), {nb_comptes_existants} compte(s)). "
                "Utilisez --reset avec confirmation explicite pour les remplacer."
            )

    supprimes = {"clients": 0, "comptes": 0, "transactions": 0}
    try:
        if reset:
            c_del, a_del, t_del = _supprimer_donnees_existantes(session)
            supprimes = {"clients": c_del, "comptes": a_del, "transactions": t_del}

        clients_par_cle: dict[str, Client] = {}
        for spec in CLIENTS_DEMO:
            client = Client(
                nom=spec["nom"],
                prenom=spec["prenom"],
                email=spec["email"],
                telephone=spec["telephone"],
                adresse=spec["adresse"],
                date_naissance=spec["date_naissance"],
            )
            session.add(client)
            session.flush()
            clients_par_cle[spec["cle"]] = client

        comptes_par_numero: dict[str, CompteBancaire] = {}
        for spec in COMPTES_DEMO:
            classe_compte = CLASSES_PAR_TYPE[spec["type_compte"]]
            compte = classe_compte(
                numero=spec["numero"],
                client=clients_par_cle[spec["client"]],
            )
            session.add(compte)
            session.flush()
            comptes_par_numero[spec["numero"]] = compte

        transactions_datees: list[tuple[Transaction, datetime]] = []
        for op in OPERATIONS_DEMO:
            kind = op[0]
            if kind == "DEPOT":
                _, numero, montant, dt = op
                tx = effectuerDepot(comptes_par_numero[numero], montant)
                transactions_datees.append((tx, dt))
            elif kind == "RETRAIT":
                _, numero, montant, dt = op
                tx = effectuerRetrait(comptes_par_numero[numero], montant)
                transactions_datees.append((tx, dt))
            elif kind == "VIREMENT":
                _, src_num, dst_num, montant, dt = op
                debit, credit = effectuerVirement(
                    session,
                    comptes_par_numero[src_num].id,
                    comptes_par_numero[dst_num].id,
                    montant,
                )
                transactions_datees.append((debit, dt))
                transactions_datees.append((credit, dt))

        session.flush()
        for tx, dt in transactions_datees:
            tx.date_operation = dt
        session.flush()

        verifier_coherence_donnees(session)
        session.commit()
    except Exception:
        session.rollback()
        if reset:
            _restaurer_sequences_postgresql(session)
        raise

    return {
        "statut": "peuple",
        "clients_crees": len(CLIENTS_DEMO),
        "comptes_crees": len(COMPTES_DEMO),
        "transactions_creees": len(transactions_datees),
        "supprimes": supprimes,
    }


def _analyser_arguments(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Peuple explicitement la base BankServices avec un jeu de données fictives."
    )
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Supprime les données actuelles (transactions, comptes, clients) avant insertion.",
    )
    parser.add_argument(
        "--confirm-reset",
        metavar="NOM_BASE",
        default=None,
        help="Confirmation explicite du nom de la base cible ('bankservices') requise avec --reset.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _analyser_arguments(argv)
    nom_base = engine.url.database or ""

    if args.reset:
        if nom_base != "bankservices":
            print(
                f"Abandon : base cible '{nom_base}' inattendue (seule 'bankservices' est autorisée).",
                file=sys.stderr,
            )
            return 1
        confirmation = args.confirm_reset
        if confirmation is None:
            confirmation = input(
                "ATTENTION : toutes les transactions, comptes et clients de 'bankservices' "
                "vont être remplacés.\nTapez 'bankservices' pour confirmer : "
            ).strip()
        if confirmation != "bankservices":
            print("Réinitialisation annulée : confirmation invalide.", file=sys.stderr)
            return 1

    with SessionLocal() as session:
        try:
            resultat = seed_demo_data(session, reset=args.reset)
        except Exception as exc:
            print(f"Échec du peuplement (rollback complet effectué) : {exc}", file=sys.stderr)
            return 1

    if resultat["statut"] == "deja_present":
        print("Les données de démonstration sont déjà présentes — aucune modification effectuée.")
    else:
        print(
            f"Base '{nom_base}' peuplée avec succès : "
            f"{resultat['clients_crees']} client(s), "
            f"{resultat['comptes_crees']} compte(s), "
            f"{resultat['transactions_creees']} transaction(s)."
        )
        if args.reset:
            sup = resultat["supprimes"]
            print(
                f"Données remplacées : {sup['clients']} client(s), "
                f"{sup['comptes']} compte(s), {sup['transactions']} transaction(s)."
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

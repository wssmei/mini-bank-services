"""Tests isolés du script de peuplement (seed_db.py) sur base SQLite."""

from decimal import Decimal
from types import SimpleNamespace

import pytest
from sqlalchemy import select

from app.models.domain import Client, CompteBancaire, CompteCourant, Transaction, TypeOperation
from app.services.banque import Banque
from app.services.clients import creerClient
from app.services.comptes import creerCompte
from app.services.rapports import construireFicheClient, construireReleveCompte
import scripts.seed_db as seed_mod
from scripts.seed_db import CLIENTS_DEMO, COMPTES_DEMO, main as seed_main, seed_demo_data


def test_seed_demo_data_cree_dataset_coherent(session):
    res = seed_demo_data(session)
    assert res["statut"] == "peuple"
    assert res["clients_crees"] == len(CLIENTS_DEMO) == 7
    assert res["comptes_crees"] == len(COMPTES_DEMO) == 10
    assert res["transactions_creees"] == 24

    clients = list(session.scalars(select(Client).order_by(Client.id)))
    noms = {(c.nom, c.prenom) for c in clients}
    assert ("Bedoui", "Denia") in noms
    assert ("Fatmi", "Douaa") in noms
    assert ("Daif", "Khaldia") in noms

    comptes = list(session.scalars(select(CompteBancaire).order_by(CompteBancaire.id)))
    numeros = [c.numero for c in comptes]
    assert len(numeros) == len(set(numeros)) == 10
    types = {c.type_compte for c in comptes}
    assert types == {"COURANT", "EPARGNE"}

    # Plusieurs clients ont plusieurs comptes
    assert any(len(c.comptes) >= 2 for c in clients)

    # Présence d'un solde négatif valide (découvert courant) et d'un compte vierge
    decouverts = [c for c in comptes if c.solde < Decimal("0.00")]
    assert len(decouverts) == 1
    assert decouverts[0].type_compte == "COURANT"
    assert decouverts[0].solde >= -CompteCourant.DECOUVERT_MAX
    assert any(c.solde == Decimal("0.00") and len(c.transactions) == 0 for c in comptes)

    # Cohérence des virements et chronologie des historiques
    txs = list(session.scalars(select(Transaction).order_by(Transaction.date_operation.asc(), Transaction.id.asc())))
    debits_vir = sum((t.montant for t in txs if t.type_operation == TypeOperation.VIREMENT_DEBIT), Decimal("0.00"))
    credits_vir = sum((t.montant for t in txs if t.type_operation == TypeOperation.VIREMENT_CREDIT), Decimal("0.00"))
    assert debits_vir == credits_vir == Decimal("17500.00")

    # Compatibilité directe avec les rapports Fiche Client & Relevé
    denia = next(c for c in clients if c.nom == "Bedoui" and c.prenom == "Denia")
    fiche = construireFicheClient(session, denia.id)
    assert fiche.nombre_comptes == 2
    assert fiche.solde_total == Decimal("119750.00")

    crt_denia = next(c for c in comptes if c.numero == "CRT-2026-001")
    releve = construireReleveCompte(
        session,
        crt_denia.id,
        crt_denia.transactions[0].date_operation.date(),
        crt_denia.transactions[-1].date_operation.date(),
    )
    assert releve.resume.solde_cloture == crt_denia.solde == Decimal("24750.00")


def test_seed_demo_data_est_idempotent(session):
    premier = seed_demo_data(session)
    assert premier["statut"] == "peuple"

    second = seed_demo_data(session)
    assert second["statut"] == "deja_present"
    assert second["clients_crees"] == 0
    assert second["comptes_crees"] == 0
    assert second["transactions_creees"] == 0

    assert len(list(session.scalars(select(Client)))) == 7
    assert len(list(session.scalars(select(CompteBancaire)))) == 10
    assert len(list(session.scalars(select(Transaction)))) == 24


def test_seed_refuse_ecrasement_sans_reset_et_remplace_avec_reset(session):
    existant = Client(nom="Ancien", prenom="Test")
    session.add(existant)
    session.commit()

    with pytest.raises(RuntimeError, match="--reset"):
        seed_demo_data(session, reset=False)

    assert len(list(session.scalars(select(Client)))) == 1

    res = seed_demo_data(session, reset=True)
    assert res["statut"] == "peuple"
    assert res["supprimes"] == {"clients": 1, "comptes": 0, "transactions": 0}
    assert res["clients_crees"] == 7
    assert res["comptes_crees"] == 10
    assert res["transactions_creees"] == 24


def test_seed_reset_est_atomique_et_annule_suppression_en_cas_d_echec(session, monkeypatch):
    existant = creerClient(session, "Ancien", "Client")
    compte = creerCompte(session, existant.id, "COURANT", numero="CRT-PRESERVE")
    Banque(session).deposer(compte.id, "250.00")

    def echec_verification(_session):
        raise RuntimeError("panne simulée avant commit")

    monkeypatch.setattr(seed_mod, "verifier_coherence_donnees", echec_verification)

    with pytest.raises(RuntimeError, match="panne simulée"):
        seed_demo_data(session, reset=True)

    session.expire_all()
    clients = list(session.scalars(select(Client)))
    comptes = list(session.scalars(select(CompteBancaire)))
    txs = list(session.scalars(select(Transaction)))
    assert [(c.nom, c.prenom) for c in clients] == [("Ancien", "Client")]
    assert [(c.numero, c.solde) for c in comptes] == [("CRT-PRESERVE", Decimal("250.00"))]
    assert len(txs) == 1


def test_seed_cli_refuse_base_non_autorisee_et_confirmation_invalide(monkeypatch):
    monkeypatch.setattr(seed_mod, "engine", SimpleNamespace(url=SimpleNamespace(database="autre_base")))
    assert seed_main(["--reset", "--confirm-reset", "bankservices"]) == 1

    monkeypatch.setattr(seed_mod, "engine", SimpleNamespace(url=SimpleNamespace(database="bankservices")))
    assert seed_main(["--reset", "--confirm-reset", "mauvais_nom"]) == 1

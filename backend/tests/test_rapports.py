"""Tests unitaires des rapports (Fiche Client, Relevé de Compte, PDF, migration)."""

import base64
from datetime import date, datetime, timezone
from decimal import Decimal
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import re
import zlib
from zoneinfo import ZoneInfo

from alembic.migration import MigrationContext
from alembic.operations import Operations
import pytest
from sqlalchemy import create_engine, inspect, text

from app.core.exceptions import ClientIntrouvableError, CompteIntrouvableError, PeriodeInvalideError
from app.models.domain import Client, CompteCourant
from app.services.banque import Banque
from app.services.clients import creerClient
from app.services.comptes import creerCompte
from app.services.pdf import (
    formater_montant_pdf,
    genererPdfFicheClient,
    genererPdfReleveCompte,
)
from app.services.rapports import construireFicheClient, construireReleveCompte

FUSEAU = ZoneInfo("Africa/Algiers")


def locale(annee, mois, jour, heure=0, minute=0, seconde=0):
    return datetime(annee, mois, jour, heure, minute, seconde, tzinfo=FUSEAU).astimezone(timezone.utc)


# --- Fiche Client ---

def test_fiche_client_sans_compte_et_sans_optionnels(session):
    client = creerClient(session, "Benali", "Yacine")
    rapport = construireFicheClient(session, client.id)

    assert rapport.client.id == client.id
    assert rapport.client.nom == "Benali"
    assert rapport.client.email is None
    assert rapport.nombre_comptes == 0
    assert rapport.solde_total == Decimal("0.00")
    assert rapport.comptes == []


def test_fiche_client_multi_comptes_avec_decouvert_et_optionnels(session):
    client = creerClient(
        session,
        "Kaci",
        "Sara",
        email="sara@example.dz",
        telephone="0550 11 22 33",
        adresse="10 Rue Liberté, Alger",
        date_naissance=date(1997, 3, 21),
    )
    c_epg = creerCompte(session, client.id, "EPARGNE", numero="EPG-1001")
    c_crt = creerCompte(session, client.id, "COURANT", numero="CRT-1002")
    banque = Banque(session)
    banque.deposer(c_epg.id, "1500.25")
    banque.retirer(c_crt.id, "500.10")  # solde -500.10 (dans découvert 5000.00)

    rapport = construireFicheClient(session, client.id)
    assert rapport.client.email == "sara@example.dz"
    assert rapport.client.date_naissance == date(1997, 3, 21)
    assert rapport.nombre_comptes == 2
    assert [c.numero for c in rapport.comptes] == ["CRT-1002", "EPG-1001"]
    assert rapport.solde_total == Decimal("1000.15")
    assert not session.dirty


def test_fiche_client_inconnu_leve_erreur(session):
    with pytest.raises(ClientIntrouvableError):
        construireFicheClient(session, 999)


# --- Relevé de Compte ---

def test_releve_compte_inconnu_ou_periode_invalide(session):
    with pytest.raises(CompteIntrouvableError):
        construireReleveCompte(session, 999, date(2026, 11, 1), date(2026, 11, 30))

    client = creerClient(session, "Benali", "Yacine")
    compte = creerCompte(session, client.id, "COURANT")
    with pytest.raises(PeriodeInvalideError):
        construireReleveCompte(session, compte.id, date(2026, 11, 20), date(2026, 11, 10))


def test_releve_calcul_ouverture_cloture_bornes_algerie_et_virements(session):
    client = creerClient(session, "Benali", "Yacine")
    a = creerCompte(session, client.id, "COURANT", numero="CRT-A")
    b = creerCompte(session, client.id, "EPARGNE", numero="EPG-B")
    banque = Banque(session)

    # Avant période (avant 2026-11-10 00:00 Algérie)
    t1 = banque.deposer(a.id, "1000.00")
    t2 = banque.retirer(a.id, "250.25")  # Dernière seconde du 09/11 -> ouverture = 749.75

    # Dans la période [2026-11-10, 2026-11-15]
    t3 = banque.deposer(a.id, "500.10")        # 10/11 00:00:00 pile -> inclus
    t4_d, t4_c = banque.virer(a.id, b.id, "300.05")
    t5 = banque.retirer(a.id, "50.00")
    t6_d, t6_c = banque.virer(b.id, a.id, "100.20")  # 15/11 23:59:59 -> inclus

    # Après période
    t7 = banque.deposer(a.id, "9000.00")       # 16/11 00:00:00 -> exclu

    for tx, dt in [
        (t1, locale(2026, 11, 5, 10, 0, 0)),
        (t2, locale(2026, 11, 9, 23, 59, 59)),
        (t3, locale(2026, 11, 10, 0, 0, 0)),
        (t4_d, locale(2026, 11, 12, 14, 0, 0)),
        (t4_c, locale(2026, 11, 12, 14, 0, 0)),
        (t5, locale(2026, 11, 13, 9, 30, 0)),
        (t6_d, locale(2026, 11, 15, 23, 59, 59)),
        (t6_c, locale(2026, 11, 15, 23, 59, 59)),
        (t7, locale(2026, 11, 16, 0, 0, 0)),
    ]:
        tx.date_operation = dt
    session.commit()

    releve = construireReleveCompte(session, a.id, date(2026, 11, 10), date(2026, 11, 15))
    r = releve.resume

    assert r.solde_ouverture == Decimal("749.75")
    assert r.total_depots == Decimal("500.10")
    assert r.total_virements_recus == Decimal("100.20")
    assert r.total_credits == Decimal("600.30")
    assert r.total_retraits == Decimal("50.00")
    assert r.total_virements_emis == Decimal("300.05")
    assert r.total_debits == Decimal("350.05")
    assert r.solde_cloture == Decimal("1000.00")
    assert r.solde_cloture == r.solde_ouverture + r.total_credits - r.total_debits
    assert r.nombre_operations == 4
    assert [op.id for op in releve.operations] == [t3.id, t4_d.id, t5.id, t6_c.id]
    assert [op.solde_apres for op in releve.operations] == [
        Decimal("1249.85"),
        Decimal("949.80"),
        Decimal("899.80"),
        Decimal("1000.00"),
    ]
    assert releve.operations[0].credit == Decimal("500.10")
    assert releve.operations[0].debit is None
    assert releve.operations[1].debit == Decimal("300.05")
    assert releve.operations[1].credit is None
    assert not session.dirty


def test_releve_chronologie_ne_se_fie_pas_aveuglement_a_solde_apres_stocke(session):
    """Même si des dates d'opération sont saisies hors ordre de création,
    le relevé recalcule séquentiellement les soldes depuis le solde d'ouverture."""
    client = creerClient(session, "Benali", "Yacine")
    compte = creerCompte(session, client.id, "COURANT")
    banque = Banque(session)

    op_a = banque.deposer(compte.id, "500.00")   # solde_apres stocké = 500
    op_b = banque.retirer(compte.id, "100.00")   # solde_apres stocké = 400
    op_c = banque.deposer(compte.id, "200.00")   # solde_apres stocké = 600

    # On inverse l'ordre temporel de op_b et op_c pour simuler des écritures antidatées
    op_a.date_operation = locale(2026, 11, 1, 10)
    op_c.date_operation = locale(2026, 11, 5, 10)  # chronologiquement AVANT op_b
    op_b.date_operation = locale(2026, 11, 6, 10)
    session.commit()

    releve = construireReleveCompte(session, compte.id, date(2026, 11, 4), date(2026, 11, 10))
    assert releve.resume.solde_ouverture == Decimal("500.00")
    assert [op.id for op in releve.operations] == [op_c.id, op_b.id]
    assert [op.solde_apres for op in releve.operations] == [Decimal("700.00"), Decimal("600.00")]
    assert releve.resume.solde_cloture == Decimal("600.00")


def test_releve_periode_vide_et_compte_sans_mouvement(session):
    client = creerClient(session, "Benali", "Yacine")
    compte = creerCompte(session, client.id, "EPARGNE")
    banque = Banque(session)

    # Nouveau compte vide
    releve_vide = construireReleveCompte(session, compte.id, date(2026, 11, 1), date(2026, 11, 30))
    assert releve_vide.resume.solde_ouverture == Decimal("0.00")
    assert releve_vide.resume.solde_cloture == Decimal("0.00")
    assert releve_vide.operations == []

    # Opération antérieure uniquement
    tx = banque.deposer(compte.id, "400.00")
    tx.date_operation = locale(2026, 10, 15, 12)
    session.commit()

    releve_sans_mvt = construireReleveCompte(session, compte.id, date(2026, 11, 1), date(2026, 11, 30))
    assert releve_sans_mvt.resume.solde_ouverture == Decimal("400.00")
    assert releve_sans_mvt.resume.solde_cloture == Decimal("400.00")
    assert releve_sans_mvt.operations == []


def test_releve_jour_unique_memes_horodatages_et_decouvert_negatif(session):
    client = creerClient(session, "Benali", "Yacine")
    compte = creerCompte(session, client.id, "COURANT")
    banque = Banque(session)

    t1 = banque.retirer(compte.id, "1000.00")
    t2 = banque.retirer(compte.id, "500.00")
    t3 = banque.deposer(compte.id, "200.00")

    meme_instant = locale(2026, 11, 20, 11, 0, 0)
    t1.date_operation = locale(2026, 11, 19, 15, 0, 0)
    t2.date_operation = meme_instant
    t3.date_operation = meme_instant
    session.commit()

    releve = construireReleveCompte(session, compte.id, date(2026, 11, 20), date(2026, 11, 20))
    assert releve.resume.solde_ouverture == Decimal("-1000.00")
    assert releve.resume.solde_cloture == Decimal("-1300.00")
    assert [op.id for op in releve.operations] == [t2.id, t3.id]
    assert [op.solde_apres for op in releve.operations] == [Decimal("-1500.00"), Decimal("-1300.00")]


# --- Génération PDF ---

def test_formatage_montant_pdf_sans_espace_insecable():
    texte = formater_montant_pdf(Decimal("-12345.67"))
    assert texte == "-12 345,67 DA"
    assert "\u00a0" not in texte and "\u202f" not in texte


def test_generation_pdf_fiche_client_et_releve_multi_pages(session):
    client = creerClient(
        session,
        "Dupont & Fils",
        "Élodie <Test>",
        email="elodie@example.dz",
    )
    compte = creerCompte(session, client.id, "COURANT", numero="CRT-PDF-01")
    banque = Banque(session)
    banque.deposer(compte.id, "50000.00")
    for _ in range(60):
        banque.retirer(compte.id, "10.00")

    fiche = construireFicheClient(session, client.id)
    pdf_fiche = genererPdfFicheClient(fiche)
    assert pdf_fiche.startswith(b"%PDF-")
    assert len(pdf_fiche) > 1500

    aujourd_hui = datetime.now(FUSEAU).date()
    releve = construireReleveCompte(session, compte.id, aujourd_hui, aujourd_hui)
    pdf_releve = genererPdfReleveCompte(releve)
    assert pdf_releve.startswith(b"%PDF-")
    assert len(pdf_releve) > 3000


def _texte_streams_pdf(pdf_bytes: bytes) -> str:
    streams = re.findall(rb"stream\r?\n(.*?)endstream", pdf_bytes, re.S)
    morceaux: list[str] = []
    for flux in streams:
        brut = flux.strip()
        if brut.endswith(b"~>"):
            brut = zlib.decompress(base64.a85decode(brut, adobe=True))
        dec = brut.decode("latin1", errors="replace")
        morceaux.append("".join(re.findall(r"\(([^()]*)\)", dec)))
    return "\n".join(morceaux)


def test_pdf_metadonnees_et_omission_champs_vides(session):
    c_vide = creerClient(session, "Benali", "Yacine")
    pdf_vide = genererPdfFicheClient(construireFicheClient(session, c_vide.id))

    assert b"/Author (BankServices)" in pdf_vide
    assert b"/Creator (BankServices Application)" in pdf_vide
    assert b"/Subject (Customer Profile Report)" in pdf_vide
    assert b"/Title (BankServices \\204 Fiche Client)" in pdf_vide
    assert f"N\\260 {c_vide.id}".encode("ascii") not in pdf_vide
    assert b"(anonymous)" not in pdf_vide

    texte_vide = _texte_streams_pdf(pdf_vide)
    assert "Benali Yacine" in texte_vide
    assert "FICHE CLIENT" in texte_vide
    assert f"FICHE CLIENT N\\260 {c_vide.id}" not in texte_vide
    assert f"Client n\\260 {c_vide.id}" not in texte_vide
    for libelle in ("DATE DE NAISSANCE", "ADRESSE E-MAIL", "T\\351l", "ADRESSE", "None"):
        assert libelle not in texte_vide

    c_complet = creerClient(
        session,
        "Kaci",
        "Sara",
        email="sara@example.dz",
        telephone="+213 550 11 22 33",
        adresse="12 Rue Didouche Mourad, Alger",
        date_naissance=date(1998, 6, 15),
    )
    compte = creerCompte(session, c_complet.id, "COURANT", numero="CRT-META-01")
    Banque(session).deposer(compte.id, "250.00")

    pdf_complet = genererPdfFicheClient(construireFicheClient(session, c_complet.id))
    texte_complet = _texte_streams_pdf(pdf_complet)
    assert "sara@example.dz" in texte_complet
    assert "15/06/1998" in texte_complet
    assert "12 Rue Didouche Mourad" in texte_complet

    today = datetime.now(FUSEAU).date()
    pdf_releve = genererPdfReleveCompte(construireReleveCompte(session, compte.id, today, today))
    assert b"/Author (BankServices)" in pdf_releve
    assert b"/Creator (BankServices Application)" in pdf_releve
    assert b"/Subject (Account Statement)" in pdf_releve
    assert b"de Compte CRT-META-01" in pdf_releve
    assert b"(anonymous)" not in pdf_releve


# --- Migration additive ---

def test_migration_alembic_preserve_donnees_existantes_et_est_idempotente(tmp_path):
    """Simule une base existante créée avant l'extension du modèle Client,
    exécute la migration Alembic deux fois et vérifie qu'aucune donnée n'est perdue."""
    db_path = tmp_path / "legacy_before_migration.db"
    engine = create_engine(f"sqlite:///{db_path}")

    with engine.begin() as conn:
        conn.execute(
            text(
                "CREATE TABLE clients ("
                "id INTEGER PRIMARY KEY, "
                "nom VARCHAR(100) NOT NULL, "
                "prenom VARCHAR(100) NOT NULL)"
            )
        )
        conn.execute(
            text(
                "CREATE TABLE comptes ("
                "id INTEGER PRIMARY KEY, "
                "numero VARCHAR(20) NOT NULL UNIQUE, "
                "solde NUMERIC(14, 2) NOT NULL, "
                "type_compte VARCHAR(20) NOT NULL, "
                "client_id INTEGER NOT NULL REFERENCES clients(id))"
            )
        )
        conn.execute(
            text("INSERT INTO clients (id, nom, prenom) VALUES (1, 'Benali', 'Yacine')")
        )
        conn.execute(
            text(
                "INSERT INTO comptes (id, numero, solde, type_compte, client_id) "
                "VALUES (10, 'CRT-LEGACY', 2500.00, 'COURANT', 1)"
            )
        )

    chemin_migration = (
        Path(__file__).resolve().parents[1]
        / "alembic"
        / "versions"
        / "0001_client_optional_fields.py"
    )
    spec = spec_from_file_location("mig_0001", chemin_migration)
    module = module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)

    with engine.begin() as conn:
        ctx = MigrationContext.configure(conn)
        with Operations.context(ctx):
            module.upgrade()
            module.upgrade()  # seconde exécution idempotente

    colonnes = {col["name"] for col in inspect(engine).get_columns("clients")}
    assert {"email", "telephone", "adresse", "date_naissance"}.issubset(colonnes)

    with engine.connect() as conn:
        row = conn.execute(
            text("SELECT id, nom, prenom, email, telephone, adresse, date_naissance FROM clients WHERE id = 1")
        ).one()
        assert tuple(row) == (1, "Benali", "Yacine", None, None, None, None)
        compte_row = conn.execute(text("SELECT numero, solde FROM comptes WHERE id = 10")).one()
        assert compte_row[0] == "CRT-LEGACY"
        assert Decimal(str(compte_row[1])) == Decimal("2500.00")

    engine.dispose()

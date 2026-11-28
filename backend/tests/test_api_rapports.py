"""Tests d'intégration API des rapports JSON et PDF (Fiche Client & Relevé)."""

from datetime import datetime, timezone
from decimal import Decimal
from zoneinfo import ZoneInfo

from app.models.domain import Transaction, TypeOperation

FUSEAU = ZoneInfo("Africa/Algiers")


def locale(annee, mois, jour, heure=0, minute=0, seconde=0):
    return datetime(annee, mois, jour, heure, minute, seconde, tzinfo=FUSEAU).astimezone(timezone.utc)


def _creer_jeu_api(api, fabrique_session):
    c_legacy = api.post("/api/v1/clients", json={"nom": "Benali", "prenom": "Yacine"}).json()
    c_complet = api.post(
        "/api/v1/clients",
        json={
            "nom": "Kaci",
            "prenom": "Sara",
            "email": "sara@example.dz",
            "telephone": "0550 11 22 33",
            "adresse": "Oran",
            "date_naissance": "1998-06-15",
        },
    ).json()

    crt = api.post(
        "/api/v1/comptes",
        json={"client_id": c_legacy["id"], "type_compte": "COURANT", "numero": "CRT-API-1"},
    ).json()
    epg = api.post(
        "/api/v1/comptes",
        json={"client_id": c_complet["id"], "type_compte": "EPARGNE", "numero": "EPG-API-2"},
    ).json()

    d1 = api.post(f"/api/v1/comptes/{crt['id']}/depots", json={"montant": "1000.00"}).json()
    v1 = api.post(
        "/api/v1/virements",
        json={"source_id": crt["id"], "destination_id": epg["id"], "montant": "250.50"},
    ).json()
    d2 = api.post(f"/api/v1/comptes/{crt['id']}/depots", json={"montant": "100.00"}).json()

    with fabrique_session() as db:
        db.get(Transaction, d1["id"]).date_operation = locale(2026, 11, 1, 10)
        db.get(Transaction, v1["debit"]["id"]).date_operation = locale(2026, 11, 10, 12)
        db.get(Transaction, v1["credit"]["id"]).date_operation = locale(2026, 11, 10, 12)
        db.get(Transaction, d2["id"]).date_operation = locale(2026, 11, 20, 9)
        db.commit()

    return {"legacy": c_legacy, "complet": c_complet, "crt": crt, "epg": epg}


def test_fiche_client_json_et_pdf(api, fabrique_session):
    jeu = _creer_jeu_api(api, fabrique_session)

    # Ancien client sans champs optionnels
    r_json = api.get(f"/api/v1/clients/{jeu['legacy']['id']}/rapport")
    assert r_json.status_code == 200
    corps = r_json.json()
    assert corps["client"]["email"] is None
    assert corps["nombre_comptes"] == 1
    assert corps["solde_total"] == "849.50"

    r_pdf = api.get(f"/api/v1/clients/{jeu['legacy']['id']}/rapport/pdf")
    assert r_pdf.status_code == 200
    assert r_pdf.headers["content-type"] == "application/pdf"
    assert (
        f"BankServices_Fiche_Client_{jeu['legacy']['id']}.pdf"
        in r_pdf.headers["content-disposition"]
    )
    assert r_pdf.content.startswith(b"%PDF-")

    # Client complet
    r_pdf2 = api.get(f"/api/v1/clients/{jeu['complet']['id']}/rapport/pdf")
    assert r_pdf2.status_code == 200
    assert r_pdf2.content.startswith(b"%PDF-")


def test_fiche_client_erreurs_404_et_422(api):
    assert api.get("/api/v1/clients/999/rapport").status_code == 404
    assert api.get("/api/v1/clients/999/rapport/pdf").status_code == 404
    assert api.get("/api/v1/clients/0/rapport/pdf").status_code == 422


def test_releve_compte_json_et_pdf(api, fabrique_session):
    jeu = _creer_jeu_api(api, fabrique_session)
    params = {"date_debut": "2026-11-10", "date_fin": "2026-11-15"}

    r_json = api.get(f"/api/v1/comptes/{jeu['crt']['id']}/releve", params=params)
    assert r_json.status_code == 200, r_json.text
    corps = r_json.json()
    assert corps["resume"]["solde_ouverture"] == "1000.00"
    assert corps["resume"]["total_virements_emis"] == "250.50"
    assert corps["resume"]["total_debits"] == "250.50"
    assert corps["resume"]["total_credits"] == "0.00"
    assert corps["resume"]["solde_cloture"] == "749.50"
    assert len(corps["operations"]) == 1
    assert corps["operations"][0]["type_operation"] == TypeOperation.VIREMENT_DEBIT

    r_pdf = api.get(f"/api/v1/comptes/{jeu['crt']['id']}/releve/pdf", params=params)
    assert r_pdf.status_code == 200
    assert r_pdf.headers["content-type"] == "application/pdf"
    assert (
        "BankServices_Releve_CRT-API-1_2026-11-10_2026-11-15.pdf"
        in r_pdf.headers["content-disposition"]
    )
    assert r_pdf.content.startswith(b"%PDF-")


def test_releve_compte_erreurs_validation(api, fabrique_session):
    jeu = _creer_jeu_api(api, fabrique_session)
    cid = jeu["crt"]["id"]

    # Paramètres manquants -> 422
    assert api.get(f"/api/v1/comptes/{cid}/releve/pdf").status_code == 422
    assert api.get(f"/api/v1/comptes/{cid}/releve", params={"date_debut": "2026-11-01"}).status_code == 422

    # Période inversée -> 400
    r_inv = api.get(
        f"/api/v1/comptes/{cid}/releve/pdf",
        params={"date_debut": "2026-11-20", "date_fin": "2026-11-10"},
    )
    assert r_inv.status_code == 400
    assert "detail" in r_inv.json()

    # Compte inconnu -> 404
    assert (
        api.get(
            "/api/v1/comptes/999/releve/pdf",
            params={"date_debut": "2026-11-01", "date_fin": "2026-11-10"},
        ).status_code
        == 404
    )

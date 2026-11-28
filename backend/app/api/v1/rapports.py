from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Response
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.rapport import FicheClientRapport, ReleveCompteRapport
from app.services import pdf as pdf_service
from app.services import rapports as service

router = APIRouter(tags=["Rapports"])

DbSession = Annotated[Session, Depends(get_db)]


@router.get("/clients/{client_id}/rapport", response_model=FicheClientRapport)
def rapport_fiche_client(client_id: Annotated[int, Path(gt=0)], db: DbSession):
    return service.construireFicheClient(db, client_id)


@router.get("/clients/{client_id}/rapport/pdf")
def rapport_fiche_client_pdf(client_id: Annotated[int, Path(gt=0)], db: DbSession):
    rapport = service.construireFicheClient(db, client_id)
    contenu = pdf_service.genererPdfFicheClient(rapport)
    nom_fichier = f"BankServices_Fiche_Client_{rapport.client.id}.pdf"
    return Response(
        content=contenu,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{nom_fichier}"'},
    )


@router.get("/comptes/{compte_id}/releve", response_model=ReleveCompteRapport)
def rapport_releve_compte(
    compte_id: Annotated[int, Path(gt=0)],
    date_debut: Annotated[date, Query()],
    date_fin: Annotated[date, Query()],
    db: DbSession,
):
    return service.construireReleveCompte(db, compte_id, date_debut, date_fin)


@router.get("/comptes/{compte_id}/releve/pdf")
def rapport_releve_compte_pdf(
    compte_id: Annotated[int, Path(gt=0)],
    date_debut: Annotated[date, Query()],
    date_fin: Annotated[date, Query()],
    db: DbSession,
):
    releve = service.construireReleveCompte(db, compte_id, date_debut, date_fin)
    contenu = pdf_service.genererPdfReleveCompte(releve)
    nom_fichier = f"BankServices_Releve_{releve.compte.numero}_{date_debut.isoformat()}_{date_fin.isoformat()}.pdf"
    return Response(
        content=contenu,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{nom_fichier}"'},
    )

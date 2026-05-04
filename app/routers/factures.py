from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
import io
from sqlalchemy.orm import Session

from app.crud import facture as crud
from app.crud import client as crud_client
from app.crud import commande as crud_commande
from app.database import get_db
from app.models.facture import StatutFacture
from app.schemas.facture import (
    FactureCreate, FactureList, FactureRead,
    FactureUpdate, SoldeClient,
)
from app.services.pdf_facture import generer_pdf_facture

router = APIRouter(
    prefix="/factures",
    tags=["Factures"],
)


def _enrichir_facture(facture) -> dict:
    """Ajoute les infos client et commande dans la réponse."""
    data = {c.key: getattr(facture, c.key) for c in facture.__table__.columns}
    if facture.client:
        data["client_nom"]       = facture.client.nom
        data["client_prenom"]    = facture.client.prenom
        data["client_entreprise"] = facture.client.entreprise
        data["client_email"]     = facture.client.email
        data["client_adresse"]   = facture.client.adresse
    if facture.commande:
        data["commande_reference"] = facture.commande.reference
    return data


# ─────────────────────────────────────────────────────────
# GET /factures — Liste filtrée et paginée
# ─────────────────────────────────────────────────────────
@router.get("/", response_model=FactureList, summary="Lister les factures")
def lister_factures(
    page: int = Query(1, ge=1),
    par_page: int = Query(20, ge=1, le=100),
    client_id: Optional[int] = Query(None, description="Filtrer par client"),
    statut: Optional[StatutFacture] = Query(None, description="Filtrer par statut"),
    date_debut: Optional[date] = Query(None, description="Date d'émission min"),
    date_fin: Optional[date] = Query(None, description="Date d'émission max"),
    db: Session = Depends(get_db),
):
    skip = (page - 1) * par_page
    factures, total = crud.get_factures(
        db, skip=skip, limit=par_page,
        client_id=client_id, statut=statut,
        date_debut=date_debut, date_fin=date_fin,
    )
    return FactureList(
        total=total, page=page, par_page=par_page,
        factures=[_enrichir_facture(f) for f in factures],
    )


# ─────────────────────────────────────────────────────────
# GET /factures/{id} — Détail d'une facture
# ─────────────────────────────────────────────────────────
@router.get("/{facture_id}", response_model=FactureRead, summary="Obtenir une facture")
def obtenir_facture(facture_id: int, db: Session = Depends(get_db)):
    facture = crud.get_facture(db, facture_id)
    if not facture:
        raise HTTPException(status_code=404, detail=f"Facture ID {facture_id} introuvable")
    return _enrichir_facture(facture)


# ─────────────────────────────────────────────────────────
# GET /factures/{id}/pdf — Télécharger le PDF
# ─────────────────────────────────────────────────────────
@router.get("/{facture_id}/pdf", summary="Télécharger la facture en PDF")
def telecharger_pdf(facture_id: int, db: Session = Depends(get_db)):
    facture = crud.get_facture(db, facture_id)
    if not facture:
        raise HTTPException(status_code=404, detail=f"Facture ID {facture_id} introuvable")

    try:
        pdf_bytes = generer_pdf_facture(facture, facture.client, facture.commande)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur génération PDF : {str(e)}")

    return StreamingResponse(
        io.BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{facture.numero_facture}.pdf"'
        },
    )


# ─────────────────────────────────────────────────────────
# GET /factures/client/{client_id}/solde — Tableau de bord
# ─────────────────────────────────────────────────────────
@router.get(
    "/client/{client_id}/solde",
    response_model=SoldeClient,
    summary="Tableau de bord soldes d'un client",
)
def solde_client(client_id: int, db: Session = Depends(get_db)):
    client = crud_client.get_client(db, client_id)
    if not client:
        raise HTTPException(status_code=404, detail=f"Client ID {client_id} introuvable")
    return crud.get_solde_client(db, client_id)


# ─────────────────────────────────────────────────────────
# POST /factures — Générer une facture depuis une commande
# ─────────────────────────────────────────────────────────
@router.post(
    "/",
    response_model=FactureRead,
    status_code=status.HTTP_201_CREATED,
    summary="Générer une facture depuis une commande",
)
def creer_facture(facture_data: FactureCreate, db: Session = Depends(get_db)):
    # Vérifier que la commande existe
    commande = crud_commande.get_commande(db, facture_data.commande_id)
    if not commande:
        raise HTTPException(
            status_code=404,
            detail=f"Commande ID {facture_data.commande_id} introuvable",
        )
    # Vérifier qu'une facture n'existe pas déjà pour cette commande
    existante = crud.get_facture_by_commande(db, facture_data.commande_id)
    if existante:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Une facture ({existante.numero_facture}) existe déjà pour cette commande",
        )
    try:
        facture = crud.create_facture(db, facture_data)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))

    return _enrichir_facture(facture)


# ─────────────────────────────────────────────────────────
# PUT /factures/{id} — Modifier une facture
# ─────────────────────────────────────────────────────────
@router.put("/{facture_id}", response_model=FactureRead, summary="Modifier une facture")
def modifier_facture(
    facture_id: int, facture_data: FactureUpdate, db: Session = Depends(get_db)
):
    updated = crud.update_facture(db, facture_id, facture_data)
    if not updated:
        raise HTTPException(status_code=404, detail=f"Facture ID {facture_id} introuvable")
    return _enrichir_facture(updated)


# ─────────────────────────────────────────────────────────
# DELETE /factures/{id} — Supprimer une facture
# ─────────────────────────────────────────────────────────
@router.delete(
    "/{facture_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Supprimer une facture",
)
def supprimer_facture(facture_id: int, db: Session = Depends(get_db)):
    deleted = crud.delete_facture(db, facture_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Facture ID {facture_id} introuvable")

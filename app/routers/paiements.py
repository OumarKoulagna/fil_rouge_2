from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.crud import paiement as crud
from app.crud import facture as crud_facture
from app.database import get_db
from app.schemas.paiement import PaiementCreate, PaiementList, PaiementRead

router = APIRouter(
    prefix="/paiements",
    tags=["Paiements"],
)


def _enrichir_paiement(paiement, solde_avant=None, solde_apres=None) -> dict:
    """Ajoute les infos de la facture dans la réponse."""
    data = {c.key: getattr(paiement, c.key) for c in paiement.__table__.columns}
    if paiement.facture:
        data["facture_numero"]     = paiement.facture.numero_facture
        data["facture_solde_avant"] = solde_avant
        data["facture_solde_apres"] = solde_apres
    return data


# ─────────────────────────────────────────────────────────
# GET /paiements — Tous les paiements (paginés)
# ─────────────────────────────────────────────────────────
@router.get("/", response_model=PaiementList, summary="Lister tous les paiements")
def lister_paiements(
    page: int = Query(1, ge=1),
    par_page: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    skip = (page - 1) * par_page
    paiements, total = crud.get_paiements(db, skip=skip, limit=par_page)
    return PaiementList(
        total=total, page=page, par_page=par_page,
        paiements=[_enrichir_paiement(p) for p in paiements],
    )


# ─────────────────────────────────────────────────────────
# GET /paiements/facture/{facture_id} — Paiements d'une facture
# ─────────────────────────────────────────────────────────
@router.get(
    "/facture/{facture_id}",
    response_model=PaiementList,
    summary="Historique des paiements d'une facture",
)
def paiements_facture(
    facture_id: int,
    page: int = Query(1, ge=1),
    par_page: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
):
    facture = crud_facture.get_facture(db, facture_id)
    if not facture:
        raise HTTPException(status_code=404, detail=f"Facture ID {facture_id} introuvable")
    skip = (page - 1) * par_page
    paiements, total = crud.get_paiements_facture(db, facture_id, skip=skip, limit=par_page)
    return PaiementList(
        total=total, page=page, par_page=par_page,
        paiements=[_enrichir_paiement(p) for p in paiements],
    )


# ─────────────────────────────────────────────────────────
# GET /paiements/{id} — Détail d'un paiement
# ─────────────────────────────────────────────────────────
@router.get("/{paiement_id}", response_model=PaiementRead, summary="Obtenir un paiement")
def obtenir_paiement(paiement_id: int, db: Session = Depends(get_db)):
    paiement = crud.get_paiement(db, paiement_id)
    if not paiement:
        raise HTTPException(status_code=404, detail=f"Paiement ID {paiement_id} introuvable")
    return _enrichir_paiement(paiement)


# ─────────────────────────────────────────────────────────
# POST /paiements — Enregistrer un paiement
# ─────────────────────────────────────────────────────────
@router.post(
    "/",
    response_model=PaiementRead,
    status_code=status.HTTP_201_CREATED,
    summary="Enregistrer un paiement (met à jour le solde automatiquement)",
)
def enregistrer_paiement(paiement_data: PaiementCreate, db: Session = Depends(get_db)):
    # Capturer le solde AVANT paiement pour la réponse
    facture = crud_facture.get_facture(db, paiement_data.facture_id)
    if not facture:
        raise HTTPException(
            status_code=404,
            detail=f"Facture ID {paiement_data.facture_id} introuvable",
        )
    solde_avant = float(facture.solde)

    try:
        paiement = crud.create_paiement(db, paiement_data)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))

    # Recharger la facture pour obtenir le solde APRÈS
    db.refresh(facture)
    solde_apres = float(facture.solde)

    return _enrichir_paiement(paiement, solde_avant=solde_avant, solde_apres=solde_apres)


# ─────────────────────────────────────────────────────────
# DELETE /paiements/{id} — Annuler un paiement
# ─────────────────────────────────────────────────────────
@router.delete(
    "/{paiement_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Annuler un paiement (recalcule le solde automatiquement)",
)
def annuler_paiement(paiement_id: int, db: Session = Depends(get_db)):
    deleted = crud.delete_paiement(db, paiement_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Paiement ID {paiement_id} introuvable")

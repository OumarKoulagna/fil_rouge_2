from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.crud import commande as crud
from app.crud import client as crud_client
from app.database import get_db
from app.models.commande import StatutCommande
from app.schemas.commande import (
    CommandeCreate, CommandeList, CommandeRead,
    CommandeStats, CommandeUpdate,
)

router = APIRouter(
    prefix="/commandes",
    tags=["Commandes"],
)


def _enrichir_commande(commande) -> dict:
    """
    Ajoute les infos client dans la réponse pour éviter
    une requête supplémentaire côté client.
    """
    data = {c.key: getattr(commande, c.key) for c in commande.__table__.columns}
    if commande.client:
        data["client_nom"]       = commande.client.nom
        data["client_prenom"]    = commande.client.prenom
        data["client_entreprise"] = commande.client.entreprise
    return data


# ─────────────────────────────────────────────────────────
# GET /commandes — Liste filtrée et paginée
# ─────────────────────────────────────────────────────────
@router.get("/", response_model=CommandeList, summary="Lister les commandes")
def lister_commandes(
    page: int = Query(1, ge=1),
    par_page: int = Query(20, ge=1, le=100),
    client_id: Optional[int] = Query(None, description="Filtrer par client"),
    statut: Optional[StatutCommande] = Query(None, description="Filtrer par statut"),
    date_debut: Optional[date] = Query(None, description="Date de commande min (YYYY-MM-DD)"),
    date_fin: Optional[date] = Query(None, description="Date de commande max (YYYY-MM-DD)"),
    db: Session = Depends(get_db),
):
    skip = (page - 1) * par_page
    commandes, total = crud.get_commandes(
        db, skip=skip, limit=par_page,
        client_id=client_id, statut=statut,
        date_debut=date_debut, date_fin=date_fin,
    )
    return CommandeList(
        total=total, page=page, par_page=par_page,
        commandes=[_enrichir_commande(c) for c in commandes],
    )


# ─────────────────────────────────────────────────────────
# GET /commandes/{id} — Détail d'une commande
# ─────────────────────────────────────────────────────────
@router.get("/{commande_id}", response_model=CommandeRead, summary="Obtenir une commande")
def obtenir_commande(commande_id: int, db: Session = Depends(get_db)):
    commande = crud.get_commande(db, commande_id)
    if not commande:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Commande ID {commande_id} introuvable",
        )
    return _enrichir_commande(commande)


# ─────────────────────────────────────────────────────────
# GET /commandes/client/{client_id} — Commandes d'un client
# ─────────────────────────────────────────────────────────
@router.get(
    "/client/{client_id}",
    response_model=CommandeList,
    summary="Commandes d'un client spécifique",
)
def commandes_du_client(
    client_id: int,
    page: int = Query(1, ge=1),
    par_page: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    # Vérifier que le client existe
    client = crud_client.get_client(db, client_id)
    if not client:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Client ID {client_id} introuvable",
        )
    skip = (page - 1) * par_page
    commandes, total = crud.get_commandes_client(db, client_id, skip=skip, limit=par_page)
    return CommandeList(
        total=total, page=page, par_page=par_page,
        commandes=[_enrichir_commande(c) for c in commandes],
    )


# ─────────────────────────────────────────────────────────
# GET /commandes/client/{client_id}/stats — Statistiques
# ─────────────────────────────────────────────────────────
@router.get(
    "/client/{client_id}/stats",
    response_model=CommandeStats,
    summary="Statistiques des commandes d'un client",
)
def stats_commandes_client(client_id: int, db: Session = Depends(get_db)):
    client = crud_client.get_client(db, client_id)
    if not client:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Client ID {client_id} introuvable",
        )
    return crud.get_stats_client(db, client_id)


# ─────────────────────────────────────────────────────────
# POST /commandes — Créer une commande
# ─────────────────────────────────────────────────────────
@router.post(
    "/",
    response_model=CommandeRead,
    status_code=status.HTTP_201_CREATED,
    summary="Créer une commande",
)
def creer_commande(commande_data: CommandeCreate, db: Session = Depends(get_db)):
    # Vérifier que le client existe
    client = crud_client.get_client(db, commande_data.client_id)
    if not client:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Client ID {commande_data.client_id} introuvable",
        )
    # Vérifier unicité de la référence si fournie
    if commande_data.reference:
        existing = crud.get_commande_by_reference(db, commande_data.reference)
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"La référence '{commande_data.reference}' est déjà utilisée",
            )
    commande = crud.create_commande(db, commande_data)
    return _enrichir_commande(commande)


# ─────────────────────────────────────────────────────────
# PUT /commandes/{id} — Modifier une commande
# ─────────────────────────────────────────────────────────
@router.put("/{commande_id}", response_model=CommandeRead, summary="Modifier une commande")
def modifier_commande(
    commande_id: int,
    commande_data: CommandeUpdate,
    db: Session = Depends(get_db),
):
    updated = crud.update_commande(db, commande_id, commande_data)
    if not updated:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Commande ID {commande_id} introuvable",
        )
    return _enrichir_commande(updated)


# ─────────────────────────────────────────────────────────
# DELETE /commandes/{id} — Supprimer une commande
# ─────────────────────────────────────────────────────────
@router.delete(
    "/{commande_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Supprimer une commande",
)
def supprimer_commande(commande_id: int, db: Session = Depends(get_db)):
    deleted = crud.delete_commande(db, commande_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Commande ID {commande_id} introuvable",
        )

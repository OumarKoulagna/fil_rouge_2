from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.crud import client as crud
from app.database import get_db
from app.schemas.client import ClientCreate, ClientList, ClientRead, ClientUpdate

router = APIRouter(
    prefix="/clients",
    tags=["Clients"],
)


# ─────────────────────────────────────────────
# GET /clients — Liste paginée des clients
# ─────────────────────────────────────────────
@router.get("/", response_model=ClientList, summary="Lister tous les clients")
def lister_clients(
    page: int = Query(1, ge=1, description="Numéro de page"),
    par_page: int = Query(20, ge=1, le=100, description="Nombre de résultats par page"),
    actif_seulement: bool = Query(False, description="Filtrer les clients actifs uniquement"),
    db: Session = Depends(get_db),
):
    skip = (page - 1) * par_page
    clients, total = crud.get_clients(db, skip=skip, limit=par_page, actif_seulement=actif_seulement)
    return ClientList(total=total, page=page, par_page=par_page, clients=clients)


# ─────────────────────────────────────────────
# GET /clients/recherche — Recherche multi-critères
# ─────────────────────────────────────────────
@router.get("/recherche", response_model=ClientList, summary="Rechercher des clients")
def rechercher_clients(
    q: str = Query(..., min_length=2, description="Terme de recherche (nom, email, entreprise...)"),
    page: int = Query(1, ge=1),
    par_page: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    skip = (page - 1) * par_page
    clients, total = crud.search_clients(db, terme=q, skip=skip, limit=par_page)
    return ClientList(total=total, page=page, par_page=par_page, clients=clients)


# ─────────────────────────────────────────────
# GET /clients/{id} — Détail d'un client
# ─────────────────────────────────────────────
@router.get("/{client_id}", response_model=ClientRead, summary="Obtenir un client par ID")
def obtenir_client(client_id: int, db: Session = Depends(get_db)):
    client = crud.get_client(db, client_id)
    if not client:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Client avec l'ID {client_id} introuvable",
        )
    return client


# ─────────────────────────────────────────────
# POST /clients — Créer un nouveau client
# ─────────────────────────────────────────────
@router.post("/", response_model=ClientRead, status_code=status.HTTP_201_CREATED, summary="Créer un client")
def creer_client(client_data: ClientCreate, db: Session = Depends(get_db)):
    # Vérification : email déjà utilisé ?
    existing = crud.get_client_by_email(db, client_data.email)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Un client avec l'email '{client_data.email}' existe déjà",
        )
    return crud.create_client(db, client_data)


# ─────────────────────────────────────────────
# PUT /clients/{id} — Mettre à jour un client
# ─────────────────────────────────────────────
@router.put("/{client_id}", response_model=ClientRead, summary="Mettre à jour un client")
def modifier_client(
    client_id: int, client_data: ClientUpdate, db: Session = Depends(get_db)
):
    # Vérification : si l'email est modifié, est-il déjà pris ?
    if client_data.email:
        existing = crud.get_client_by_email(db, client_data.email)
        if existing and existing.id != client_id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"L'email '{client_data.email}' est déjà utilisé par un autre client",
            )

    updated = crud.update_client(db, client_id, client_data)
    if not updated:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Client avec l'ID {client_id} introuvable",
        )
    return updated


# ─────────────────────────────────────────────
# DELETE /clients/{id} — Supprimer un client
# ─────────────────────────────────────────────
@router.delete(
    "/{client_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Supprimer un client",
)
def supprimer_client(client_id: int, db: Session = Depends(get_db)):
    deleted = crud.delete_client(db, client_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Client avec l'ID {client_id} introuvable",
        )

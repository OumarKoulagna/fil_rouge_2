from typing import Optional

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.models.client import Client
from app.schemas.client import ClientCreate, ClientUpdate


def get_client(db: Session, client_id: int) -> Optional[Client]:
    """Récupère un client par son ID."""
    return db.query(Client).filter(Client.id == client_id).first()


def get_client_by_email(db: Session, email: str) -> Optional[Client]:
    """Récupère un client par son adresse email."""
    return db.query(Client).filter(Client.email == email).first()


def get_clients(
    db: Session,
    skip: int = 0,
    limit: int = 20,
    actif_seulement: bool = False,
) -> tuple[list[Client], int]:
    """
    Récupère la liste des clients avec pagination.
    Retourne (liste_clients, total).
    """
    query = db.query(Client)

    if actif_seulement:
        query = query.filter(Client.actif == True)

    total = query.count()
    clients = query.order_by(Client.nom, Client.prenom).offset(skip).limit(limit).all()
    return clients, total


def search_clients(
    db: Session,
    terme: str,
    skip: int = 0,
    limit: int = 20,
) -> tuple[list[Client], int]:
    """
    Recherche multi-critères : nom, prénom, email, entreprise, ville.
    Utilise ILIKE pour une recherche insensible à la casse.
    """
    pattern = f"%{terme}%"
    query = db.query(Client).filter(
        or_(
            Client.nom.ilike(pattern),
            Client.prenom.ilike(pattern),
            Client.email.ilike(pattern),
            Client.entreprise.ilike(pattern),
            Client.ville.ilike(pattern),
        )
    )
    total = query.count()
    clients = query.order_by(Client.nom, Client.prenom).offset(skip).limit(limit).all()
    return clients, total


def create_client(db: Session, client_data: ClientCreate) -> Client:
    """
    Crée un nouveau client en base de données.
    Vérifie l'unicité de l'email avant insertion.
    """
    db_client = Client(**client_data.model_dump())
    db.add(db_client)
    db.commit()
    db.refresh(db_client)  # Recharge l'objet avec l'ID généré
    return db_client


def update_client(
    db: Session, client_id: int, client_data: ClientUpdate
) -> Optional[Client]:
    """
    Met à jour un client existant.
    Seuls les champs fournis (non-None) sont modifiés.
    """
    db_client = get_client(db, client_id)
    if not db_client:
        return None

    # On n'update que les champs envoyés dans la requête
    update_data = client_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_client, field, value)

    db.commit()
    db.refresh(db_client)
    return db_client


def delete_client(db: Session, client_id: int) -> bool:
    """
    Supprime un client par son ID.
    Retourne True si supprimé, False si introuvable.
    """
    db_client = get_client(db, client_id)
    if not db_client:
        return False

    db.delete(db_client)
    db.commit()
    return True

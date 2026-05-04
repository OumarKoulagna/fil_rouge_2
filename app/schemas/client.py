from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr, field_validator


# ─────────────────────────────────────────────
# Schéma de base (champs communs)
# ─────────────────────────────────────────────
class ClientBase(BaseModel):
    nom: str
    prenom: str
    email: EmailStr
    telephone: Optional[str] = None
    entreprise: Optional[str] = None
    adresse: Optional[str] = None
    ville: Optional[str] = None
    code_postal: Optional[str] = None
    pays: str = "France"
    actif: bool = True
    notes: Optional[str] = None

    @field_validator("nom", "prenom")
    @classmethod
    def not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Ce champ ne peut pas être vide")
        return v.strip()


# ─────────────────────────────────────────────
# Schéma pour la CRÉATION d'un client (POST)
# ─────────────────────────────────────────────
class ClientCreate(ClientBase):
    """Données requises pour créer un nouveau client."""
    pass


# ─────────────────────────────────────────────
# Schéma pour la MISE À JOUR d'un client (PUT)
# Tous les champs sont optionnels (patch partiel)
# ─────────────────────────────────────────────
class ClientUpdate(BaseModel):
    nom: Optional[str] = None
    prenom: Optional[str] = None
    email: Optional[EmailStr] = None
    telephone: Optional[str] = None
    entreprise: Optional[str] = None
    adresse: Optional[str] = None
    ville: Optional[str] = None
    code_postal: Optional[str] = None
    pays: Optional[str] = None
    actif: Optional[bool] = None
    notes: Optional[str] = None


# ─────────────────────────────────────────────
# Schéma pour la LECTURE d'un client (GET)
# Retourné par l'API dans les réponses
# ─────────────────────────────────────────────
class ClientRead(ClientBase):
    id: int
    date_creation: datetime
    date_modification: datetime

    class Config:
        from_attributes = True  # Permet de lire depuis un objet SQLAlchemy


# ─────────────────────────────────────────────
# Schéma pour la liste paginée de clients
# ─────────────────────────────────────────────
class ClientList(BaseModel):
    total: int
    page: int
    par_page: int
    clients: list[ClientRead]

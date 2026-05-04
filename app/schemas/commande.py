from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, field_validator, model_validator

from app.models.commande import StatutCommande


# ─────────────────────────────────────────────────────────
# Schéma de base (champs communs)
# ─────────────────────────────────────────────────────────
class CommandeBase(BaseModel):
    client_id: int
    reference: str
    date_commande: date
    date_livraison_prevue: Optional[date] = None
    montant_ht: Decimal
    taux_tva: Decimal = Decimal("20.00")
    statut: StatutCommande = StatutCommande.EN_ATTENTE
    description: Optional[str] = None
    notes: Optional[str] = None

    @field_validator("montant_ht")
    @classmethod
    def montant_positif(cls, v: Decimal) -> Decimal:
        if v <= 0:
            raise ValueError("Le montant HT doit être supérieur à 0")
        return v

    @field_validator("taux_tva")
    @classmethod
    def tva_valide(cls, v: Decimal) -> Decimal:
        if v < 0 or v > 100:
            raise ValueError("Le taux de TVA doit être entre 0 et 100")
        return v


# ─────────────────────────────────────────────────────────
# Schéma CRÉATION (POST)
# Le montant TTC est calculé automatiquement côté serveur
# ─────────────────────────────────────────────────────────
class CommandeCreate(CommandeBase):
    """
    Données pour créer une commande.
    montant_ttc n'est pas saisi : il est calculé = HT * (1 + TVA/100)
    """
    pass


# ─────────────────────────────────────────────────────────
# Schéma MISE À JOUR (PUT) — tous les champs optionnels
# ─────────────────────────────────────────────────────────
class CommandeUpdate(BaseModel):
    date_commande: Optional[date] = None
    date_livraison_prevue: Optional[date] = None
    date_livraison_reelle: Optional[date] = None
    montant_ht: Optional[Decimal] = None
    taux_tva: Optional[Decimal] = None
    statut: Optional[StatutCommande] = None
    description: Optional[str] = None
    notes: Optional[str] = None

    @model_validator(mode="after")
    def livraison_reelle_requiert_statut(self):
        """Si une date de livraison réelle est fournie, le statut doit être LIVREE."""
        if self.date_livraison_reelle and self.statut not in (
            StatutCommande.LIVREE, None
        ):
            raise ValueError(
                "Une date de livraison réelle ne peut être saisie que si le statut est LIVREE"
            )
        return self


# ─────────────────────────────────────────────────────────
# Schéma LECTURE (GET) — retourné par l'API
# ─────────────────────────────────────────────────────────
class CommandeRead(CommandeBase):
    id: int
    montant_ttc: Decimal
    date_livraison_reelle: Optional[date] = None
    date_creation: datetime
    date_modification: datetime

    # Informations client embarquées (évite une requête supplémentaire)
    client_nom: Optional[str] = None
    client_prenom: Optional[str] = None
    client_entreprise: Optional[str] = None

    class Config:
        from_attributes = True


# ─────────────────────────────────────────────────────────
# Schéma LISTE paginée
# ─────────────────────────────────────────────────────────
class CommandeList(BaseModel):
    total: int
    page: int
    par_page: int
    commandes: list[CommandeRead]


# ─────────────────────────────────────────────────────────
# Schéma STATISTIQUES commandes d'un client
# ─────────────────────────────────────────────────────────
class CommandeStats(BaseModel):
    total_commandes: int
    montant_total_ttc: Decimal
    commandes_en_cours: int
    commandes_livrees: int
    commandes_annulees: int
    commandes_en_attente: int

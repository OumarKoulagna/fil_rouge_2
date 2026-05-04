from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, field_validator

from app.models.facture import StatutFacture


class FactureBase(BaseModel):
    commande_id: int
    client_id: int
    date_emission: date
    date_echeance: date
    montant_ht: Decimal
    taux_tva: Decimal = Decimal("20.00")
    montant_ttc: Decimal
    notes: Optional[str] = None

    @field_validator("date_echeance")
    @classmethod
    def echeance_apres_emission(cls, v, info):
        emission = info.data.get("date_emission")
        if emission and v < emission:
            raise ValueError("La date d'échéance doit être postérieure à la date d'émission")
        return v


# ─────────────────────────────────────────────
# Création (POST)
# ─────────────────────────────────────────────
class FactureCreate(BaseModel):
    """
    Pour créer une facture, on fournit juste la commande_id.
    Tous les montants et infos client sont repris automatiquement
    depuis la commande.
    """
    commande_id: int
    date_echeance: Optional[date] = None   # Si None → émission + 30 jours
    notes: Optional[str] = None


# ─────────────────────────────────────────────
# Mise à jour (PUT) — champs modifiables limités
# ─────────────────────────────────────────────
class FactureUpdate(BaseModel):
    date_echeance: Optional[date] = None
    statut: Optional[StatutFacture] = None
    notes: Optional[str] = None


# ─────────────────────────────────────────────
# Lecture (GET)
# ─────────────────────────────────────────────
class FactureRead(BaseModel):
    id: int
    commande_id: int
    client_id: int
    numero_facture: str
    date_emission: date
    date_echeance: date
    montant_ht: Decimal
    taux_tva: Decimal
    montant_ttc: Decimal
    montant_paye: Decimal
    solde: Decimal
    statut: StatutFacture
    notes: Optional[str] = None
    date_creation: datetime
    date_modification: datetime

    # Infos client embarquées
    client_nom: Optional[str] = None
    client_prenom: Optional[str] = None
    client_entreprise: Optional[str] = None
    client_email: Optional[str] = None
    client_adresse: Optional[str] = None

    # Infos commande embarquées
    commande_reference: Optional[str] = None

    class Config:
        from_attributes = True


# ─────────────────────────────────────────────
# Liste paginée
# ─────────────────────────────────────────────
class FactureList(BaseModel):
    total: int
    page: int
    par_page: int
    factures: list[FactureRead]


# ─────────────────────────────────────────────
# Tableau de bord soldes (widget fiche client)
# ─────────────────────────────────────────────
class SoldeClient(BaseModel):
    client_id: int
    total_facture: Decimal
    total_paye: Decimal
    total_solde: Decimal
    nb_impayees: int
    nb_en_cours: int
    nb_soldees: int
    nb_annulees: int

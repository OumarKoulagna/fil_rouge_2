from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, field_validator

from app.models.paiement import MethodePaiement


class PaiementBase(BaseModel):
    facture_id: int
    montant: Decimal
    date_paiement: date
    methode: MethodePaiement
    reference_externe: Optional[str] = None
    notes: Optional[str] = None

    @field_validator("montant")
    @classmethod
    def montant_positif(cls, v: Decimal) -> Decimal:
        if v <= 0:
            raise ValueError("Le montant du paiement doit être supérieur à 0")
        return v


# ─────────────────────────────────────────────
# Création (POST)
# ─────────────────────────────────────────────
class PaiementCreate(PaiementBase):
    """
    Créer un paiement.
    Le solde de la facture est recalculé automatiquement après enregistrement.
    """
    pass


# ─────────────────────────────────────────────
# Lecture (GET)
# ─────────────────────────────────────────────
class PaiementRead(PaiementBase):
    id: int
    date_creation: datetime

    # Infos de la facture embarquées
    facture_numero: Optional[str] = None
    facture_solde_avant: Optional[Decimal] = None
    facture_solde_apres: Optional[Decimal] = None

    class Config:
        from_attributes = True


# ─────────────────────────────────────────────
# Liste paginée
# ─────────────────────────────────────────────
class PaiementList(BaseModel):
    total: int
    page: int
    par_page: int
    paiements: list[PaiementRead]

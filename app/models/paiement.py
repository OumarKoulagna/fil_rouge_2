from datetime import date, datetime
from enum import Enum as PyEnum

from sqlalchemy import Column, Date, DateTime, Enum, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import relationship

from app.database import Base


class MethodePaiement(str, PyEnum):
    """Méthodes de paiement acceptées."""
    CARTE_BANCAIRE = "CARTE_BANCAIRE"
    VIREMENT       = "VIREMENT"
    CHEQUE         = "CHEQUE"
    ESPECES        = "ESPECES"
    PRELEVEMENT    = "PRELEVEMENT"


class Paiement(Base):
    """
    Table 'paiements' dans PostgreSQL.
    Chaque paiement est lié à une facture.
    Un paiement partiel est possible (ex : acompte puis solde).
    """

    __tablename__ = "paiements"

    # Clé primaire
    id = Column(Integer, primary_key=True, index=True)

    # Clé étrangère vers la facture
    facture_id = Column(
        Integer,
        ForeignKey("factures.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Montant de ce paiement
    montant = Column(Numeric(10, 2), nullable=False)

    # Date du paiement (peut être différente de la date d'enregistrement)
    date_paiement = Column(Date, nullable=False, default=date.today)

    # Méthode de paiement
    methode = Column(
        Enum(MethodePaiement, name="methode_paiement"),
        nullable=False,
    )

    # Référence externe (N° chèque, référence virement, etc.)
    reference_externe = Column(String(100), nullable=True)

    # Notes libres
    notes = Column(Text, nullable=True)

    # Horodatage d'enregistrement
    date_creation = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relation ORM
    facture = relationship("Facture", back_populates="paiements")

    def __repr__(self):
        return (
            f"<Paiement(id={self.id}, facture_id={self.facture_id}, "
            f"montant={self.montant}, methode={self.methode})>"
        )

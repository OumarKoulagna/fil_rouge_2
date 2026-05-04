from datetime import date, datetime
from enum import Enum as PyEnum

from sqlalchemy import (
    Column, Date, DateTime, Enum, ForeignKey,
    Integer, Numeric, String, Text,
)
from sqlalchemy.orm import relationship

from app.database import Base


class StatutFacture(str, PyEnum):
    """
    Cycle de vie d'une facture :
    IMPAYEE → EN_COURS (paiement partiel) → SOLDEE (paiement total)
    ANNULEE : facture annulée manuellement
    """
    IMPAYEE  = "IMPAYEE"
    EN_COURS = "EN_COURS"
    SOLDEE   = "SOLDEE"
    ANNULEE  = "ANNULEE"


class Facture(Base):
    """
    Table 'factures' dans PostgreSQL.
    Une facture est liée à une commande et à un client (dénormalisé
    pour éviter une jointure supplémentaire lors de l'affichage).
    """

    __tablename__ = "factures"

    # Clé primaire
    id = Column(Integer, primary_key=True, index=True)

    # Clé étrangère vers la commande (une commande → une facture)
    commande_id = Column(
        Integer,
        ForeignKey("commandes.id", ondelete="RESTRICT"),
        nullable=False,
        unique=True,   # 1 commande = 1 seule facture
        index=True,
    )

    # Clé étrangère vers le client (dénormalisé pour la performance)
    client_id = Column(
        Integer,
        ForeignKey("clients.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    # Numéro de facture unique : F-2024-0001
    numero_facture = Column(String(50), unique=True, index=True, nullable=False)

    # Dates
    date_emission  = Column(Date, nullable=False, default=date.today)
    date_echeance  = Column(Date, nullable=False)   # 30j après émission par défaut

    # Montants
    montant_ht     = Column(Numeric(10, 2), nullable=False)
    taux_tva       = Column(Numeric(5, 2),  nullable=False, default=20.00)
    montant_ttc    = Column(Numeric(10, 2), nullable=False)
    montant_paye   = Column(Numeric(10, 2), nullable=False, default=0)
    solde          = Column(Numeric(10, 2), nullable=False)  # = TTC - payé

    # Statut
    statut = Column(
        Enum(StatutFacture, name="statut_facture"),
        nullable=False,
        default=StatutFacture.IMPAYEE,
    )

    # Notes libres
    notes = Column(Text, nullable=True)

    # Horodatage
    date_creation     = Column(DateTime, default=datetime.utcnow, nullable=False)
    date_modification = Column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    # Relations ORM
    commande  = relationship("Commande",  back_populates="facture")
    client    = relationship("Client",    back_populates="factures")
    paiements = relationship("Paiement",  back_populates="facture",
                             cascade="all, delete-orphan")

    def __repr__(self):
        return (
            f"<Facture(id={self.id}, numero={self.numero_facture}, "
            f"statut={self.statut}, solde={self.solde})>"
        )

from datetime import date, datetime
from enum import Enum as PyEnum

from sqlalchemy import (
    Column, Date, DateTime, Enum, ForeignKey,
    Integer, Numeric, String, Text,
)
from sqlalchemy.orm import relationship

from app.database import Base


class StatutCommande(str, PyEnum):
    """Statuts possibles d'une commande."""
    EN_ATTENTE = "EN_ATTENTE"
    EN_COURS   = "EN_COURS"
    LIVREE     = "LIVREE"
    ANNULEE    = "ANNULEE"


class Commande(Base):
    """
    Table 'commandes' dans PostgreSQL.
    Chaque commande est liée à un client (relation Many-to-One).
    ondelete=RESTRICT : impossible de supprimer un client qui a des commandes.
    """

    __tablename__ = "commandes"

    # Clé primaire
    id = Column(Integer, primary_key=True, index=True)

    # Clé étrangère vers la table clients
    client_id = Column(
        Integer,
        ForeignKey("clients.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    # Référence unique : CMD-2024-0001
    reference = Column(String(50), unique=True, index=True, nullable=False)

    # Dates (type Date = jour uniquement, plus adapté que DateTime pour les commandes)
    date_commande         = Column(Date, nullable=False, default=date.today)
    date_livraison_prevue = Column(Date, nullable=True)
    date_livraison_reelle = Column(Date, nullable=True)

    # Montants (Numeric évite les erreurs d'arrondi des floats)
    montant_ht  = Column(Numeric(10, 2), nullable=False)
    taux_tva    = Column(Numeric(5, 2),  nullable=False, default=20.00)
    montant_ttc = Column(Numeric(10, 2), nullable=False)

    # Statut de la commande
    statut = Column(
        Enum(StatutCommande, name="statut_commande"),
        nullable=False,
        default=StatutCommande.EN_ATTENTE,
    )

    # Informations complémentaires
    description = Column(Text, nullable=True)
    notes       = Column(Text, nullable=True)

    # Horodatage automatique
    date_creation     = Column(DateTime, default=datetime.utcnow, nullable=False)
    date_modification = Column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    # Relations ORM bidirectionnelles
    client  = relationship("Client",  back_populates="commandes")
    facture = relationship("Facture", back_populates="commande", uselist=False)

    def __repr__(self):
        return f"<Commande(id={self.id}, ref={self.reference}, statut={self.statut})>"

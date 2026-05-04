from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, Integer, String, Text
from sqlalchemy.orm import relationship

from app.database import Base


class Client(Base):
    """
    Table 'clients' dans PostgreSQL.
    Représente un client dans le CRM.
    """

    __tablename__ = "clients"

    # Clé primaire auto-incrémentée
    id = Column(Integer, primary_key=True, index=True)

    # Informations personnelles
    nom = Column(String(100), nullable=False)
    prenom = Column(String(100), nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    telephone = Column(String(20), nullable=True)

    # Informations professionnelles
    entreprise = Column(String(200), nullable=True)
    adresse = Column(Text, nullable=True)
    ville = Column(String(100), nullable=True)
    code_postal = Column(String(10), nullable=True)
    pays = Column(String(100), default="France")

    # Statut du client
    actif = Column(Boolean, default=True, nullable=False)
    notes = Column(Text, nullable=True)

    # Horodatage automatique
    date_creation = Column(DateTime, default=datetime.utcnow, nullable=False)
    date_modification = Column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    # Relations ORM (chargées à la demande — lazy loading)
    commandes = relationship("Commande", back_populates="client", lazy="dynamic")
    factures  = relationship("Facture",  back_populates="client",  lazy="dynamic")

    def __repr__(self):
        return f"<Client(id={self.id}, nom={self.nom}, prenom={self.prenom}, email={self.email})>"

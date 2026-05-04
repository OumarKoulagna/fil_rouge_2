from decimal import Decimal
from typing import Optional

from sqlalchemy.orm import Session

from app.models.facture import StatutFacture
from app.models.paiement import Paiement
from app.schemas.paiement import PaiementCreate


def get_paiement(db: Session, paiement_id: int) -> Optional[Paiement]:
    return db.query(Paiement).filter(Paiement.id == paiement_id).first()


def get_paiements_facture(
    db: Session, facture_id: int, skip: int = 0, limit: int = 50
) -> tuple[list[Paiement], int]:
    """Tous les paiements d'une facture, triés du plus récent au plus ancien."""
    query = db.query(Paiement).filter(Paiement.facture_id == facture_id)
    total = query.count()
    paiements = query.order_by(Paiement.date_paiement.desc()).offset(skip).limit(limit).all()
    return paiements, total


def get_paiements(
    db: Session, skip: int = 0, limit: int = 20
) -> tuple[list[Paiement], int]:
    """Tous les paiements (toutes factures confondues)."""
    query = db.query(Paiement)
    total = query.count()
    paiements = query.order_by(Paiement.date_paiement.desc()).offset(skip).limit(limit).all()
    return paiements, total


def create_paiement(db: Session, paiement_data: PaiementCreate) -> Paiement:
    """
    Enregistre un paiement et met à jour automatiquement le solde de la facture.

    Logique de protection :
    - On ne peut pas payer une facture ANNULEE.
    - On ne peut pas payer plus que le solde restant.
    - Après paiement : recalcul du solde + mise à jour du statut facture.
    """
    from app.crud.facture import get_facture, recalculer_solde
    from app.models.facture import Facture

    db_facture = get_facture(db, paiement_data.facture_id)
    if not db_facture:
        raise ValueError(f"Facture {paiement_data.facture_id} introuvable")

    if db_facture.statut == StatutFacture.ANNULEE:
        raise ValueError("Impossible d'enregistrer un paiement sur une facture annulée")

    if db_facture.statut == StatutFacture.SOLDEE:
        raise ValueError("Cette facture est déjà soldée")

    montant = Decimal(str(paiement_data.montant))
    solde_actuel = Decimal(str(db_facture.solde))

    if montant > solde_actuel:
        raise ValueError(
            f"Le montant ({montant} €) dépasse le solde restant ({solde_actuel} €)"
        )

    # Création du paiement
    db_paiement = Paiement(**paiement_data.model_dump())
    db.add(db_paiement)
    db.flush()  # Flush pour obtenir l'ID sans commit

    # Recalcul automatique du solde de la facture
    recalculer_solde(db, paiement_data.facture_id)

    db.commit()
    db.refresh(db_paiement)
    return db_paiement


def delete_paiement(db: Session, paiement_id: int) -> bool:
    """
    Supprime un paiement et recalcule le solde de la facture associée.
    Utile pour corriger une erreur de saisie.
    """
    from app.crud.facture import recalculer_solde

    db_paiement = get_paiement(db, paiement_id)
    if not db_paiement:
        return False

    facture_id = db_paiement.facture_id
    db.delete(db_paiement)
    db.flush()

    # Recalcul du solde après suppression
    recalculer_solde(db, facture_id)

    db.commit()
    return True

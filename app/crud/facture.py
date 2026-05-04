from datetime import date, timedelta
from decimal import Decimal
from typing import Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.commande import Commande
from app.models.facture import Facture, StatutFacture
from app.schemas.facture import FactureCreate, FactureUpdate


# ─────────────────────────────────────────────────────────
# Utilitaire : numérotation automatique
# ─────────────────────────────────────────────────────────
def _generer_numero_facture(db: Session) -> str:
    """Génère un numéro de facture unique : F-YYYY-NNNN."""
    annee = date.today().year
    count = (
        db.query(func.count(Facture.id))
        .filter(func.extract("year", Facture.date_creation) == annee)
        .scalar()
    )
    return f"F-{annee}-{count + 1:04d}"


def _calculer_statut(montant_ttc: Decimal, montant_paye: Decimal) -> StatutFacture:
    """
    Détermine le statut de la facture selon les paiements :
    - 0 payé      → IMPAYEE
    - partiel      → EN_COURS
    - total (≥TTC) → SOLDEE
    """
    if montant_paye <= 0:
        return StatutFacture.IMPAYEE
    elif montant_paye >= montant_ttc:
        return StatutFacture.SOLDEE
    else:
        return StatutFacture.EN_COURS


# ─────────────────────────────────────────────────────────
# LECTURE
# ─────────────────────────────────────────────────────────
def get_facture(db: Session, facture_id: int) -> Optional[Facture]:
    return db.query(Facture).filter(Facture.id == facture_id).first()


def get_facture_by_numero(db: Session, numero: str) -> Optional[Facture]:
    return db.query(Facture).filter(Facture.numero_facture == numero).first()


def get_facture_by_commande(db: Session, commande_id: int) -> Optional[Facture]:
    return db.query(Facture).filter(Facture.commande_id == commande_id).first()


def get_factures(
    db: Session,
    skip: int = 0,
    limit: int = 20,
    client_id: Optional[int] = None,
    statut: Optional[StatutFacture] = None,
    date_debut: Optional[date] = None,
    date_fin: Optional[date] = None,
) -> tuple[list[Facture], int]:
    """Liste les factures avec filtres cumulables."""
    query = db.query(Facture)

    if client_id:
        query = query.filter(Facture.client_id == client_id)
    if statut:
        query = query.filter(Facture.statut == statut)
    if date_debut:
        query = query.filter(Facture.date_emission >= date_debut)
    if date_fin:
        query = query.filter(Facture.date_emission <= date_fin)

    total = query.count()
    factures = query.order_by(Facture.date_emission.desc()).offset(skip).limit(limit).all()
    return factures, total


def get_solde_client(db: Session, client_id: int) -> dict:
    """Tableau de bord soldes pour un client."""
    base = db.query(Facture).filter(Facture.client_id == client_id)

    total_ttc  = db.query(func.sum(Facture.montant_ttc)).filter(Facture.client_id == client_id).scalar() or Decimal("0")
    total_paye = db.query(func.sum(Facture.montant_paye)).filter(Facture.client_id == client_id).scalar() or Decimal("0")
    total_solde= db.query(func.sum(Facture.solde)).filter(Facture.client_id == client_id).scalar() or Decimal("0")

    return {
        "client_id":     client_id,
        "total_facture": Decimal(str(total_ttc)),
        "total_paye":    Decimal(str(total_paye)),
        "total_solde":   Decimal(str(total_solde)),
        "nb_impayees":   base.filter(Facture.statut == StatutFacture.IMPAYEE).count(),
        "nb_en_cours":   base.filter(Facture.statut == StatutFacture.EN_COURS).count(),
        "nb_soldees":    base.filter(Facture.statut == StatutFacture.SOLDEE).count(),
        "nb_annulees":   base.filter(Facture.statut == StatutFacture.ANNULEE).count(),
    }


# ─────────────────────────────────────────────────────────
# CRÉATION — depuis une commande existante
# ─────────────────────────────────────────────────────────
def create_facture(db: Session, facture_data: FactureCreate) -> Facture:
    """
    Génère une facture à partir d'une commande.
    Tous les montants sont copiés depuis la commande.
    La date d'échéance par défaut est émission + 30 jours.
    """
    commande = db.query(Commande).filter(Commande.id == facture_data.commande_id).first()
    if not commande:
        raise ValueError(f"Commande {facture_data.commande_id} introuvable")

    today = date.today()
    echeance = facture_data.date_echeance or (today + timedelta(days=30))
    montant_ttc = Decimal(str(commande.montant_ttc))

    db_facture = Facture(
        commande_id    = commande.id,
        client_id      = commande.client_id,
        numero_facture = _generer_numero_facture(db),
        date_emission  = today,
        date_echeance  = echeance,
        montant_ht     = Decimal(str(commande.montant_ht)),
        taux_tva       = Decimal(str(commande.taux_tva)),
        montant_ttc    = montant_ttc,
        montant_paye   = Decimal("0.00"),
        solde          = montant_ttc,
        statut         = StatutFacture.IMPAYEE,
        notes          = facture_data.notes,
    )
    db.add(db_facture)
    db.commit()
    db.refresh(db_facture)
    return db_facture


# ─────────────────────────────────────────────────────────
# MISE À JOUR
# ─────────────────────────────────────────────────────────
def update_facture(
    db: Session, facture_id: int, facture_data: FactureUpdate
) -> Optional[Facture]:
    db_facture = get_facture(db, facture_id)
    if not db_facture:
        return None

    update_data = facture_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_facture, field, value)

    db.commit()
    db.refresh(db_facture)
    return db_facture


# ─────────────────────────────────────────────────────────
# MISE À JOUR DU SOLDE (appelée après chaque paiement)
# ─────────────────────────────────────────────────────────
def recalculer_solde(db: Session, facture_id: int) -> Facture:
    """
    Recalcule montant_paye, solde et statut de la facture
    à partir de tous ses paiements enregistrés.
    """
    from app.models.paiement import Paiement

    db_facture = get_facture(db, facture_id)
    if not db_facture:
        raise ValueError(f"Facture {facture_id} introuvable")

    total_paye = (
        db.query(func.sum(Paiement.montant))
        .filter(Paiement.facture_id == facture_id)
        .scalar()
    ) or Decimal("0.00")

    total_paye = Decimal(str(total_paye))
    montant_ttc = Decimal(str(db_facture.montant_ttc))

    db_facture.montant_paye = total_paye
    db_facture.solde        = montant_ttc - total_paye
    db_facture.statut       = _calculer_statut(montant_ttc, total_paye)

    db.commit()
    db.refresh(db_facture)
    return db_facture


# ─────────────────────────────────────────────────────────
# SUPPRESSION
# ─────────────────────────────────────────────────────────
def delete_facture(db: Session, facture_id: int) -> bool:
    db_facture = get_facture(db, facture_id)
    if not db_facture:
        return False
    db.delete(db_facture)
    db.commit()
    return True

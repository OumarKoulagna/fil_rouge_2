from datetime import date
from decimal import Decimal
from typing import Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.commande import Commande, StatutCommande
from app.schemas.commande import CommandeCreate, CommandeUpdate


# ─────────────────────────────────────────────────────────
# Utilitaire : génération de la référence unique
# ─────────────────────────────────────────────────────────
def _generer_reference(db: Session) -> str:
    """
    Génère une référence automatique au format CMD-YYYY-NNNN.
    Exemple : CMD-2024-0042
    """
    annee = date.today().year
    # Compte les commandes de l'année en cours
    count = (
        db.query(func.count(Commande.id))
        .filter(func.extract("year", Commande.date_creation) == annee)
        .scalar()
    )
    return f"CMD-{annee}-{count + 1:04d}"


def _calculer_ttc(montant_ht: Decimal, taux_tva: Decimal) -> Decimal:
    """Calcule le montant TTC arrondi à 2 décimales."""
    return round(montant_ht * (1 + taux_tva / 100), 2)


# ─────────────────────────────────────────────────────────
# LECTURE
# ─────────────────────────────────────────────────────────
def get_commande(db: Session, commande_id: int) -> Optional[Commande]:
    return db.query(Commande).filter(Commande.id == commande_id).first()


def get_commande_by_reference(db: Session, reference: str) -> Optional[Commande]:
    return db.query(Commande).filter(Commande.reference == reference).first()


def get_commandes(
    db: Session,
    skip: int = 0,
    limit: int = 20,
    client_id: Optional[int] = None,
    statut: Optional[StatutCommande] = None,
    date_debut: Optional[date] = None,
    date_fin: Optional[date] = None,
) -> tuple[list[Commande], int]:
    """
    Liste les commandes avec filtres combinables :
    - par client
    - par statut (EN_ATTENTE, EN_COURS, LIVREE, ANNULEE)
    - par plage de dates
    """
    query = db.query(Commande)

    if client_id:
        query = query.filter(Commande.client_id == client_id)
    if statut:
        query = query.filter(Commande.statut == statut)
    if date_debut:
        query = query.filter(Commande.date_commande >= date_debut)
    if date_fin:
        query = query.filter(Commande.date_commande <= date_fin)

    total = query.count()
    commandes = (
        query.order_by(Commande.date_commande.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    return commandes, total


def get_commandes_client(
    db: Session, client_id: int, skip: int = 0, limit: int = 20
) -> tuple[list[Commande], int]:
    """Toutes les commandes d'un client spécifique, triées par date décroissante."""
    query = db.query(Commande).filter(Commande.client_id == client_id)
    total = query.count()
    commandes = query.order_by(Commande.date_commande.desc()).offset(skip).limit(limit).all()
    return commandes, total


def get_stats_client(db: Session, client_id: int) -> dict:
    """Calcule les statistiques des commandes pour un client donné."""
    base = db.query(Commande).filter(Commande.client_id == client_id)

    total = base.count()
    montant_total = (
        db.query(func.sum(Commande.montant_ttc))
        .filter(Commande.client_id == client_id)
        .scalar()
    ) or Decimal("0.00")

    return {
        "total_commandes":    total,
        "montant_total_ttc":  Decimal(str(montant_total)),
        "commandes_en_cours": base.filter(Commande.statut == StatutCommande.EN_COURS).count(),
        "commandes_livrees":  base.filter(Commande.statut == StatutCommande.LIVREE).count(),
        "commandes_annulees": base.filter(Commande.statut == StatutCommande.ANNULEE).count(),
        "commandes_en_attente": base.filter(Commande.statut == StatutCommande.EN_ATTENTE).count(),
    }


# ─────────────────────────────────────────────────────────
# CRÉATION
# ─────────────────────────────────────────────────────────
def create_commande(db: Session, commande_data: CommandeCreate) -> Commande:
    """
    Crée une commande.
    - La référence est générée automatiquement si non fournie.
    - Le montant TTC est calculé automatiquement.
    """
    data = commande_data.model_dump()

    # Calcul automatique du TTC
    data["montant_ttc"] = _calculer_ttc(data["montant_ht"], data["taux_tva"])

    # Génération de la référence si vide ou absente
    if not data.get("reference"):
        data["reference"] = _generer_reference(db)

    db_commande = Commande(**data)
    db.add(db_commande)
    db.commit()
    db.refresh(db_commande)
    return db_commande


# ─────────────────────────────────────────────────────────
# MISE À JOUR
# ─────────────────────────────────────────────────────────
def update_commande(
    db: Session, commande_id: int, commande_data: CommandeUpdate
) -> Optional[Commande]:
    """
    Met à jour une commande.
    Recalcule le TTC si le HT ou la TVA changent.
    """
    db_commande = get_commande(db, commande_id)
    if not db_commande:
        return None

    update_data = commande_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_commande, field, value)

    # Recalcul du TTC si les montants ont changé
    if "montant_ht" in update_data or "taux_tva" in update_data:
        db_commande.montant_ttc = _calculer_ttc(
            db_commande.montant_ht, db_commande.taux_tva
        )

    db.commit()
    db.refresh(db_commande)
    return db_commande


# ─────────────────────────────────────────────────────────
# SUPPRESSION
# ─────────────────────────────────────────────────────────
def delete_commande(db: Session, commande_id: int) -> bool:
    """Supprime une commande. Retourne True si supprimée, False si introuvable."""
    db_commande = get_commande(db, commande_id)
    if not db_commande:
        return False
    db.delete(db_commande)
    db.commit()
    return True

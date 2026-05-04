from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from app.config import settings

# Création du moteur SQLAlchemy
engine = create_engine(
    settings.database_url,
    echo=settings.debug,  # Affiche les requêtes SQL en mode debug
)

# Session locale - chaque requête API aura sa propre session
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Classe de base pour tous les modèles SQLAlchemy
Base = declarative_base()


def get_db():
    """
    Dépendance FastAPI : ouvre une session DB pour chaque requête,
    puis la ferme automatiquement après la réponse.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

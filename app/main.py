import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from app.config import settings
from app.database import Base, engine
from app.routers import clients_router, commandes_router, factures_router, paiements_router

# ─────────────────────────────────────────────
# Création des tables au démarrage
# (en production, utiliser Alembic à la place)
# ─────────────────────────────────────────────
Base.metadata.create_all(bind=engine)

# ─────────────────────────────────────────────
# Instance de l'application FastAPI
# ─────────────────────────────────────────────
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="""
    ## API REST - Application de Gestion Clients (CRM)

    ### Modules disponibles :
    - **Clients** : CRUD complet avec recherche et pagination ✅
    - **Commandes** : CRUD + filtres statut/date + stats client ✅
    - **Factures** : Génération auto + PDF + suivi soldes ✅
    - **Paiements** : Enregistrement + recalcul solde automatique ✅
    - **Export** : *(à venir - Phase 4)*
    - **Auth / Rôles** : *(à venir - Phase 5)*
    """,
    docs_url="/docs",       # Interface Swagger UI
    redoc_url="/redoc",     # Interface ReDoc
)

# ─────────────────────────────────────────────
# Middleware CORS (pour les futures interfaces web/desktop)
# ─────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # En production : restreindre aux domaines autorisés
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─────────────────────────────────────────────
# Enregistrement des routers
# ─────────────────────────────────────────────
app.include_router(clients_router,   prefix="/api/v1")
app.include_router(commandes_router, prefix="/api/v1")
app.include_router(factures_router,  prefix="/api/v1")
app.include_router(paiements_router, prefix="/api/v1")

# ─────────────────────────────────────────────
# Route racine → sert le frontend HTML
# ─────────────────────────────────────────────
@app.get("/", tags=["Accueil"])
def accueil():
    """Sert l'interface frontend CRM."""
    frontend_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend.html")
    if os.path.exists(frontend_path):
        return FileResponse(frontend_path, media_type="text/html")
    return {
        "application": settings.app_name,
        "version": settings.app_version,
        "documentation": "/docs",
        "statut": "en ligne",
    }


@app.get("/health", tags=["Santé"])
def health_check():
    """Vérifie que l'API est opérationnelle."""
    return {"statut": "ok"}

from app.routers.clients import router as clients_router
from app.routers.commandes import router as commandes_router
from app.routers.factures import router as factures_router
from app.routers.paiements import router as paiements_router

__all__ = ["clients_router", "commandes_router", "factures_router", "paiements_router"]

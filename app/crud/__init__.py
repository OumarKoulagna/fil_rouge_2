from app.crud.client import (
    get_client,
    get_clients,
    get_client_by_email,
    create_client,
    update_client,
    delete_client,
    search_clients,
)
from app.crud.commande import (
    get_commande,
    get_commande_by_reference,
    get_commandes,
    get_commandes_client,
    get_stats_client,
    create_commande,
    update_commande,
    delete_commande,
)

from app.crud.facture import (
    get_facture,
    get_facture_by_numero,
    get_facture_by_commande,
    get_factures,
    get_solde_client,
    create_facture,
    update_facture,
    recalculer_solde,
    delete_facture,
)
from app.crud.paiement import (
    get_paiement,
    get_paiements,
    get_paiements_facture,
    create_paiement,
    delete_paiement,
)

__all__ = [
    # Clients
    "get_client", "get_clients", "get_client_by_email",
    "create_client", "update_client", "delete_client", "search_clients",
    # Commandes
    "get_commande", "get_commande_by_reference", "get_commandes",
    "get_commandes_client", "get_stats_client",
    "create_commande", "update_commande", "delete_commande",
    # Factures
    "get_facture", "get_facture_by_numero", "get_facture_by_commande",
    "get_factures", "get_solde_client", "create_facture",
    "update_facture", "recalculer_solde", "delete_facture",
    # Paiements
    "get_paiement", "get_paiements", "get_paiements_facture",
    "create_paiement", "delete_paiement",
]

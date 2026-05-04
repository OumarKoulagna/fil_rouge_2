"""
Service de génération de factures PDF.
Utilise ReportLab pour produire un document professionnel.
"""
import io
from decimal import Decimal

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
)


# ─── Palette de couleurs ────────────────────────────────────
BLEU_PRINCIPAL = colors.HexColor("#1F3864")
BLEU_CLAIR     = colors.HexColor("#BDD7EE")
GRIS_TEXTE     = colors.HexColor("#404040")
GRIS_LEGER     = colors.HexColor("#F2F2F2")
VERT_SOLDE     = colors.HexColor("#375623")
ORANGE_ENCOURS = colors.HexColor("#ED7D31")
ROUGE_IMPAYE   = colors.HexColor("#C00000")


def generer_pdf_facture(facture, client, commande) -> bytes:
    """
    Génère le PDF d'une facture et retourne les bytes du fichier.

    Arguments :
        facture  : objet SQLAlchemy Facture
        client   : objet SQLAlchemy Client
        commande : objet SQLAlchemy Commande

    Retourne : bytes du PDF (à envoyer en StreamingResponse)
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=2 * cm,
        leftMargin=2 * cm,
        topMargin=2 * cm,
        bottomMargin=2 * cm,
    )

    styles = getSampleStyleSheet()
    elements = []

    # ── Style personnalisé ──────────────────────────────────
    titre_style = ParagraphStyle(
        "Titre", parent=styles["Normal"],
        fontSize=22, fontName="Helvetica-Bold",
        textColor=BLEU_PRINCIPAL, spaceAfter=4,
    )
    sous_titre_style = ParagraphStyle(
        "SousTitre", parent=styles["Normal"],
        fontSize=11, fontName="Helvetica",
        textColor=GRIS_TEXTE,
    )
    section_style = ParagraphStyle(
        "Section", parent=styles["Normal"],
        fontSize=10, fontName="Helvetica-Bold",
        textColor=BLEU_PRINCIPAL, spaceBefore=8, spaceAfter=4,
    )
    normal_style = ParagraphStyle(
        "Normal2", parent=styles["Normal"],
        fontSize=10, fontName="Helvetica",
        textColor=GRIS_TEXTE, leading=14,
    )
    small_style = ParagraphStyle(
        "Small", parent=styles["Normal"],
        fontSize=8, fontName="Helvetica",
        textColor=colors.grey,
    )

    # ══════════════════════════════════════════════════════════
    # EN-TÊTE : Logo + Titre FACTURE
    # ══════════════════════════════════════════════════════════
    header_data = [[
        Paragraph("<b>FIL ROUGE 2</b><br/><font size=9 color='grey'>Application CRM</font>", titre_style),
        Paragraph(
            f"<b>FACTURE</b><br/>"
            f"<font size=11 color='#1F3864'>{facture.numero_facture}</font>",
            ParagraphStyle("FactureNum", parent=styles["Normal"],
                           fontSize=22, fontName="Helvetica-Bold",
                           textColor=BLEU_PRINCIPAL, alignment=2)
        ),
    ]]
    header_table = Table(header_data, colWidths=[9 * cm, 8 * cm])
    header_table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 12),
    ]))
    elements.append(header_table)
    elements.append(HRFlowable(width="100%", thickness=2, color=BLEU_PRINCIPAL))
    elements.append(Spacer(1, 0.4 * cm))

    # ══════════════════════════════════════════════════════════
    # DATES : Émission + Échéance + Statut
    # ══════════════════════════════════════════════════════════
    statut_couleur = {
        "IMPAYEE":  "#C00000",
        "EN_COURS": "#ED7D31",
        "SOLDEE":   "#375623",
        "ANNULEE":  "#7F7F7F",
    }.get(str(facture.statut.value if hasattr(facture.statut, 'value') else facture.statut), "#404040")

    dates_data = [[
        Paragraph(f"<b>Date d'émission :</b> {facture.date_emission.strftime('%d/%m/%Y')}", normal_style),
        Paragraph(f"<b>Date d'échéance :</b> {facture.date_echeance.strftime('%d/%m/%Y')}", normal_style),
        Paragraph(
            f"<b>Statut :</b> <font color='{statut_couleur}'><b>"
            f"{facture.statut.value if hasattr(facture.statut, 'value') else facture.statut}"
            f"</b></font>",
            normal_style
        ),
    ]]
    dates_table = Table(dates_data, colWidths=[6 * cm, 6 * cm, 5 * cm])
    dates_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), GRIS_LEGER),
        ("ROWPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("BOX", (0, 0), (-1, -1), 0.5, colors.lightgrey),
    ]))
    elements.append(dates_table)
    elements.append(Spacer(1, 0.6 * cm))

    # ══════════════════════════════════════════════════════════
    # COORDONNÉES : Émetteur + Client
    # ══════════════════════════════════════════════════════════
    elements.append(Paragraph("COORDONNÉES", section_style))

    nom_client = f"{client.prenom} {client.nom}"
    entreprise = client.entreprise or ""
    adresse = client.adresse or ""
    ville = f"{client.code_postal or ''} {client.ville or ''}".strip()
    email = client.email or ""
    tel = client.telephone or ""

    coords_data = [[
        # Colonne émetteur (votre société)
        Paragraph(
            "<b>Émetteur</b><br/>"
            "Fil Rouge 2 SARL<br/>"
            "123 Rue de l'Innovation<br/>"
            "75001 Paris<br/>"
            "SIRET : 123 456 789 00010<br/>"
            "TVA : FR 12 345678900",
            normal_style
        ),
        # Colonne client
        Paragraph(
            f"<b>Facturé à</b><br/>"
            f"{nom_client}<br/>"
            f"{entreprise}<br/>"
            f"{adresse}<br/>"
            f"{ville}<br/>"
            f"Email : {email}<br/>"
            f"Tél : {tel}",
            normal_style
        ),
    ]]
    coords_table = Table(coords_data, colWidths=[8.5 * cm, 8.5 * cm])
    coords_table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("BOX", (0, 0), (0, 0), 0.5, colors.lightgrey),
        ("BOX", (1, 0), (1, 0), 0.5, BLEU_PRINCIPAL),
        ("BACKGROUND", (0, 0), (0, 0), GRIS_LEGER),
        ("BACKGROUND", (1, 0), (1, 0), BLEU_CLAIR),
    ]))
    elements.append(coords_table)
    elements.append(Spacer(1, 0.6 * cm))

    # ══════════════════════════════════════════════════════════
    # RÉFÉRENCE COMMANDE
    # ══════════════════════════════════════════════════════════
    elements.append(Paragraph("DÉTAIL DE LA COMMANDE", section_style))
    ref_data = [
        ["Référence commande", "Date commande", "Description"],
        [
            commande.reference,
            commande.date_commande.strftime("%d/%m/%Y"),
            commande.description or "Prestation de services",
        ],
    ]
    ref_table = Table(ref_data, colWidths=[5 * cm, 4 * cm, 8 * cm])
    ref_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), BLEU_PRINCIPAL),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, GRIS_LEGER]),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ROWPADDING", (0, 0), (-1, -1), 7),
        ("BOX", (0, 0), (-1, -1), 0.5, colors.lightgrey),
        ("INNERGRID", (0, 0), (-1, -1), 0.3, colors.lightgrey),
    ]))
    elements.append(ref_table)
    elements.append(Spacer(1, 0.6 * cm))

    # ══════════════════════════════════════════════════════════
    # TABLEAU DES MONTANTS
    # ══════════════════════════════════════════════════════════
    elements.append(Paragraph("MONTANTS", section_style))

    montant_ht  = Decimal(str(facture.montant_ht))
    taux_tva    = Decimal(str(facture.taux_tva))
    montant_tva = round(montant_ht * taux_tva / 100, 2)
    montant_ttc = Decimal(str(facture.montant_ttc))
    montant_paye= Decimal(str(facture.montant_paye))
    solde       = Decimal(str(facture.solde))

    montants_data = [
        ["Désignation", "Montant"],
        ["Montant HT",  f"{montant_ht:,.2f} €"],
        [f"TVA ({taux_tva}%)", f"{montant_tva:,.2f} €"],
        ["TOTAL TTC",   f"{montant_ttc:,.2f} €"],
        ["Déjà payé",   f"- {montant_paye:,.2f} €"],
        ["SOLDE À PAYER", f"{solde:,.2f} €"],
    ]
    montants_table = Table(montants_data, colWidths=[10 * cm, 7 * cm])
    montants_table.setStyle(TableStyle([
        # En-tête
        ("BACKGROUND", (0, 0), (-1, 0), BLEU_PRINCIPAL),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        # Corps
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("ALIGN", (1, 0), (1, -1), "RIGHT"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -2), [colors.white, GRIS_LEGER]),
        ("ROWPADDING", (0, 0), (-1, -1), 7),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        # Ligne TOTAL TTC
        ("BACKGROUND", (0, 3), (-1, 3), BLEU_CLAIR),
        ("FONTNAME", (0, 3), (-1, 3), "Helvetica-Bold"),
        # Ligne SOLDE (dernière)
        ("BACKGROUND", (0, -1), (-1, -1), BLEU_PRINCIPAL),
        ("TEXTCOLOR", (0, -1), (-1, -1), colors.white),
        ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, -1), (-1, -1), 12),
        # Bordures
        ("BOX", (0, 0), (-1, -1), 0.5, colors.lightgrey),
        ("INNERGRID", (0, 0), (-1, -1), 0.3, colors.lightgrey),
        ("LINEABOVE", (0, -1), (-1, -1), 1.5, BLEU_PRINCIPAL),
    ]))
    elements.append(montants_table)
    elements.append(Spacer(1, 0.8 * cm))

    # ══════════════════════════════════════════════════════════
    # CONDITIONS DE PAIEMENT
    # ══════════════════════════════════════════════════════════
    elements.append(HRFlowable(width="100%", thickness=0.5, color=colors.lightgrey))
    elements.append(Spacer(1, 0.3 * cm))
    elements.append(Paragraph(
        "<b>Conditions de paiement</b> : Paiement à 30 jours date de facture. "
        "En cas de retard, des pénalités de 3 fois le taux légal seront appliquées. "
        "Indemnité forfaitaire de recouvrement : 40 €.",
        small_style
    ))
    elements.append(Spacer(1, 0.2 * cm))
    elements.append(Paragraph(
        "<b>Coordonnées bancaires</b> : IBAN FR76 1234 5678 9012 3456 7890 123 — "
        "BIC BNPAFRPPXXX — Banque Nationale de Paris",
        small_style
    ))

    # ══════════════════════════════════════════════════════════
    # PIED DE PAGE
    # ══════════════════════════════════════════════════════════
    elements.append(Spacer(1, 0.5 * cm))
    elements.append(HRFlowable(width="100%", thickness=1, color=BLEU_PRINCIPAL))
    elements.append(Paragraph(
        f"Fil Rouge 2 SARL — SIRET 123 456 789 00010 — TVA FR 12 345678900 — "
        f"Facture générée le {__import__('datetime').date.today().strftime('%d/%m/%Y')}",
        small_style
    ))

    # ── Génération ───────────────────────────────────────────
    doc.build(elements)
    pdf_bytes = buffer.getvalue()
    buffer.close()
    return pdf_bytes

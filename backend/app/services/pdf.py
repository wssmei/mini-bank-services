"""Génération de documents PDF bancaires avec ReportLab (A4, multi-pages).

Lecture seule : reçoit des objets Pydantic déjà calculés et renvoie des octets PDF.
Les montants utilisent un espace ASCII comme séparateur de milliers afin de garantir
un rendu sans glyphe manquant avec les polices standards Type1.
"""

from datetime import date, datetime
from decimal import Decimal
import io
from xml.sax.saxutils import escape
from zoneinfo import ZoneInfo

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.platypus import Flowable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.schemas.rapport import FicheClientRapport, ReleveCompteRapport

FUSEAU_ALGER = ZoneInfo("Africa/Algiers")

NOM_APPLICATION = "BankServices"
AUTEUR_PDF = "BankServices"
CREATEUR_PDF = "BankServices Application"

NAVY = colors.HexColor("#173B63")
PRIMARY = colors.HexColor("#2563A6")
TEAL = colors.HexColor("#14B8A6")
SLATE_BG = colors.HexColor("#F4F7FA")
CARD_BG = colors.HexColor("#F8FAFC")
SOFT_BLUE = colors.HexColor("#EEF3F8")
BORDER = colors.HexColor("#CBD5E1")
HAIRLINE = colors.HexColor("#E2E8F0")
INK = colors.HexColor("#1E293B")
MUTED = colors.HexColor("#64748B")
CREDIT_INK = colors.HexColor("#15803D")
DEBIT_INK = colors.HexColor("#B45309")
DANGER_INK = colors.HexColor("#DC2626")

LIBELLES_TYPE_COMPTE = {"COURANT": "Compte courant", "EPARGNE": "Compte épargne"}


def formater_montant_pdf(valeur: Decimal, devise: str = "DA") -> str:
    """Formate un Decimal exact avec séparateur de milliers ASCII et virgule décimale."""
    quantifie = Decimal(valeur).quantize(Decimal("0.01"))
    texte = f"{quantifie:.2f}"
    entier, decimales = texte.split(".")
    negatif = entier.startswith("-")
    chiffres = entier[1:] if negatif else entier

    groupes: list[str] = []
    while chiffres:
        groupes.append(chiffres[-3:])
        chiffres = chiffres[:-3]
    entier_formate = " ".join(reversed(groupes))
    signe = "-" if negatif else ""
    return f"{signe}{entier_formate},{decimales} {devise}".strip()


def formater_date_fr(valeur: date) -> str:
    return valeur.strftime("%d/%m/%Y")


def formater_date_heure_alger(valeur: datetime) -> str:
    local = valeur.astimezone(FUSEAU_ALGER)
    return local.strftime("%d/%m/%Y %H:%M")


def _p(texte: str, style: ParagraphStyle) -> Paragraph:
    return Paragraph(escape(str(texte)), style)


class _CanvasNumerote(canvas.Canvas):
    """Canvas A4 unifié BankServices avec métadonnées PDF et pagination 'Page X / Y'."""

    def __init__(
        self,
        *args,
        titre_doc: str,
        date_gen_texte: str,
        nom_banque: str,
        pdf_title: str,
        pdf_subject: str,
        **kwargs,
    ):
        super().__init__(*args, **kwargs)
        self._pages_sauvegardees: list[dict] = []
        self._titre_doc = titre_doc
        self._date_gen_texte = date_gen_texte
        self._nom_banque = nom_banque or NOM_APPLICATION
        self._pdf_title = pdf_title
        self._pdf_subject = pdf_subject
        self._appliquer_metadonnees()

    def _appliquer_metadonnees(self) -> None:
        self.setTitle(self._pdf_title)
        self.setAuthor(AUTEUR_PDF)
        self.setSubject(self._pdf_subject)
        self.setCreator(CREATEUR_PDF)

    def showPage(self):
        self._pages_sauvegardees.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        total = len(self._pages_sauvegardees)
        for etat in self._pages_sauvegardees:
            self.__dict__.update(etat)
            self._dessiner_cadre(total)
            super().showPage()
        self._appliquer_metadonnees()
        super().save()

    def _dessiner_cadre(self, total_pages: int) -> None:
        largeur, hauteur = A4
        marge_x = 16 * mm

        self.saveState()

        # Emblème géométrique BankServices (en-tête gauche)
        badge_x = marge_x
        badge_y = hauteur - 21 * mm
        badge_taille = 9.5 * mm
        self.setFillColor(NAVY)
        self.roundRect(badge_x, badge_y, badge_taille, badge_taille, 2 * mm, stroke=0, fill=1)

        # Colonnes stylisées dans le badge
        self.setFillColor(colors.white)
        self.setStrokeColor(colors.white)
        self.setLineWidth(1.0)
        cx = badge_x + badge_taille / 2
        self.line(cx - 3 * mm, badge_y + 2.2 * mm, cx + 3 * mm, badge_y + 2.2 * mm)
        self.line(cx - 2 * mm, badge_y + 2.4 * mm, cx - 2 * mm, badge_y + 5.6 * mm)
        self.line(cx, badge_y + 2.4 * mm, cx, badge_y + 5.6 * mm)
        self.line(cx + 2 * mm, badge_y + 2.4 * mm, cx + 2 * mm, badge_y + 5.6 * mm)
        p = self.beginPath()
        p.moveTo(cx - 3.2 * mm, badge_y + 5.8 * mm)
        p.lineTo(cx, badge_y + 7.7 * mm)
        p.lineTo(cx + 3.2 * mm, badge_y + 5.8 * mm)
        p.close()
        self.drawPath(p, stroke=0, fill=1)

        # Identité de l'application
        texte_x = badge_x + badge_taille + 3 * mm
        self.setFillColor(NAVY)
        self.setFont("Helvetica-Bold", 13)
        self.drawString(texte_x, hauteur - 15 * mm, self._nom_banque)
        self.setFillColor(MUTED)
        self.setFont("Helvetica", 8)
        self.drawString(texte_x, hauteur - 19 * mm, "Services Bancaires & Consultation")

        # Titre document et horodatage à droite
        self.setFillColor(PRIMARY)
        self.setFont("Helvetica-Bold", 11)
        self.drawRightString(largeur - marge_x, hauteur - 15 * mm, self._titre_doc)
        self.setFillColor(MUTED)
        self.setFont("Helvetica", 8)
        self.drawRightString(
            largeur - marge_x,
            hauteur - 19 * mm,
            f"Édité le {self._date_gen_texte} (Algérie)",
        )

        # Ligne de séparation en-tête
        self.setStrokeColor(TEAL)
        self.setLineWidth(1.4)
        self.line(marge_x, hauteur - 24 * mm, largeur - marge_x, hauteur - 24 * mm)

        # Pied de page unifié
        self.setStrokeColor(BORDER)
        self.setLineWidth(0.6)
        self.line(marge_x, 14 * mm, largeur - marge_x, 14 * mm)
        self.setFillColor(MUTED)
        self.setFont("Helvetica", 7.5)
        self.drawString(
            marge_x,
            10 * mm,
            f"{self._nom_banque} — Document informatif généré automatiquement (UTC+1 / Africa/Algiers)",
        )
        self.drawRightString(
            largeur - marge_x,
            10 * mm,
            f"Page {self.getPageNumber()} / {total_pages}",
        )

        self.restoreState()


class _CarteProfilClient(Flowable):
    """Bloc d'identité client en grille structurée sans tableau administratif."""

    def __init__(self, client, largeur: float, styles: dict[str, ParagraphStyle]):
        super().__init__()
        self.client = client
        self.width = largeur
        self.styles = styles

        self._pad_x = 7 * mm
        self._pad_top = 5.5 * mm
        self._pad_bottom = 5.5 * mm
        self._gap_cols = 8 * mm
        self._gap_rows = 4 * mm

        self._nom_paragraph = Paragraph(
            f"{escape(client.nom)} {escape(client.prenom)}",
            styles["profil_nom"],
        )

        champs: list[tuple[str, str]] = []
        if client.date_naissance is not None:
            champs.append(("DATE DE NAISSANCE", formater_date_fr(client.date_naissance)))
        if client.email is not None:
            champs.append(("ADRESSE E-MAIL", client.email))
        if client.telephone is not None:
            champs.append(("TÉLÉPHONE", client.telephone))
        if client.adresse is not None:
            champs.append(("ADRESSE", client.adresse))

        self._paires: list[tuple[Paragraph, Paragraph]] = [
            (_p(libelle, styles["grille_label"]), _p(valeur, styles["grille_valeur"]))
            for libelle, valeur in champs
        ]
        self._ranges: list[list[tuple[Paragraph, Paragraph, float, float]]] = []
        self._nom_h = 0.0
        self._header_h = 0.0
        self._grid_h = 0.0

    def wrap(self, availWidth, availHeight):
        col_w = (self.width - 2 * self._pad_x - self._gap_cols) / 2
        nom_avail_w = self.width - 2 * self._pad_x
        _, self._nom_h = self._nom_paragraph.wrap(nom_avail_w, availHeight)
        self._header_h = self._nom_h

        self._ranges = []
        self._grid_h = 0.0
        if self._paires:
            rangees_brutes = [
                self._paires[i : i + 2] for i in range(0, len(self._paires), 2)
            ]
            for idx, rangee in enumerate(rangees_brutes):
                rangee_mesuree: list[tuple[Paragraph, Paragraph, float, float]] = []
                h_max = 0.0
                for p_lbl, p_val in rangee:
                    _, h_lbl = p_lbl.wrap(col_w, availHeight)
                    _, h_val = p_val.wrap(col_w, availHeight)
                    h_item = h_lbl + 1.2 * mm + h_val
                    h_max = max(h_max, h_item)
                    rangee_mesuree.append((p_lbl, p_val, h_lbl, h_val))
                self._ranges.append((rangee_mesuree, h_max))
                self._grid_h += h_max
                if idx < len(rangees_brutes) - 1:
                    self._grid_h += self._gap_rows

        separation_h = (6.5 * mm) if self._ranges else 0.0
        self.height = self._pad_top + self._header_h + separation_h + self._grid_h + self._pad_bottom
        return self.width, self.height

    def draw(self):
        c = self.canv
        c.saveState()

        # Carte principale arrondie avec liseré latéral
        c.setFillColor(CARD_BG)
        c.setStrokeColor(BORDER)
        c.setLineWidth(0.75)
        c.roundRect(0, 0, self.width, self.height, 2.5 * mm, stroke=1, fill=1)

        c.setFillColor(PRIMARY)
        c.roundRect(0, 0, 2.2 * mm, self.height, 1.0 * mm, stroke=0, fill=1)
        c.rect(1.1 * mm, 0, 1.1 * mm, self.height, stroke=0, fill=1)

        # En-tête : nom complet du client sans identifiant interne
        top_y = self.height - self._pad_top
        nom_y = top_y - self._nom_h
        self._nom_paragraph.drawOn(c, self._pad_x, nom_y)

        if self._ranges:
            sep_y = top_y - self._header_h - 3.2 * mm
            c.setStrokeColor(HAIRLINE)
            c.setLineWidth(0.7)
            c.line(self._pad_x, sep_y, self.width - self._pad_x, sep_y)

            col_w = (self.width - 2 * self._pad_x - self._gap_cols) / 2
            cur_y = sep_y - 3.3 * mm
            for rangee_mesuree, h_max in self._ranges:
                for col_idx, (p_lbl, p_val, h_lbl, h_val) in enumerate(rangee_mesuree):
                    x = self._pad_x + col_idx * (col_w + self._gap_cols)
                    y_lbl = cur_y - h_lbl
                    p_lbl.drawOn(c, x, y_lbl)
                    y_val = y_lbl - 1.2 * mm - h_val
                    p_val.drawOn(c, x, y_val)
                cur_y -= h_max + self._gap_rows

        c.restoreState()


class _CartesSyntheseAvoirs(Flowable):
    """Deux cartes KPI côte à côte pour la synthèse des avoirs du client."""

    def __init__(self, nombre_comptes: int, solde_total_txt: str, largeur: float, negatif: bool = False):
        super().__init__()
        self.nombre_comptes = nombre_comptes
        self.solde_total_txt = solde_total_txt
        self.width = largeur
        self.height = 19 * mm
        self.negatif = negatif

    def wrap(self, availWidth, availHeight):
        return self.width, self.height

    def draw(self):
        c = self.canv
        gap = 5 * mm
        card_w = (self.width - gap) / 2
        c.saveState()

        cartes = [
            (0.0, "NOMBRE DE COMPTES DÉTENUS", str(self.nombre_comptes), NAVY, CARD_BG),
            (
                card_w + gap,
                "SOLDE TOTAL CUMULÉ",
                self.solde_total_txt,
                DANGER_INK if self.negatif else NAVY,
                SOFT_BLUE,
            ),
        ]
        for x, label, valeur, val_color, bg_color in cartes:
            c.setFillColor(bg_color)
            c.setStrokeColor(BORDER)
            c.setLineWidth(0.7)
            c.roundRect(x, 0, card_w, self.height, 2 * mm, stroke=1, fill=1)

            c.setFillColor(MUTED)
            c.setFont("Helvetica-Bold", 7.5)
            c.drawString(x + 5 * mm, self.height - 6.2 * mm, label)

            c.setFillColor(val_color)
            c.setFont("Helvetica-Bold", 13.5)
            c.drawString(x + 5 * mm, 4.5 * mm, valeur)

        c.restoreState()


def _styles() -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    return {
        "titre_section": ParagraphStyle(
            "TitreSection",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=10.5,
            leading=14,
            textColor=NAVY,
            spaceBefore=6,
            spaceAfter=6,
        ),
        "profil_nom": ParagraphStyle(
            "ProfilNom",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=14.5,
            leading=17.5,
            textColor=NAVY,
            alignment=TA_LEFT,
        ),
        "grille_label": ParagraphStyle(
            "GrilleLabel",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=7.3,
            leading=9.5,
            textColor=MUTED,
            alignment=TA_LEFT,
        ),
        "grille_valeur": ParagraphStyle(
            "GrilleValeur",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=9.3,
            leading=12.5,
            textColor=INK,
            alignment=TA_LEFT,
        ),
        "cellule": ParagraphStyle(
            "Cellule",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=8.5,
            leading=11.5,
            textColor=INK,
            alignment=TA_LEFT,
        ),
        "cellule_gras": ParagraphStyle(
            "CelluleGras",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=8.5,
            leading=11.5,
            textColor=NAVY,
            alignment=TA_LEFT,
        ),
        "cellule_label": ParagraphStyle(
            "CelluleLabel",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=8,
            leading=11,
            textColor=MUTED,
            alignment=TA_LEFT,
        ),
        "cellule_droite": ParagraphStyle(
            "CelluleDroite",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=8.5,
            leading=11.5,
            textColor=INK,
            alignment=TA_RIGHT,
        ),
        "entete_tableau": ParagraphStyle(
            "EnteteTableau",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=8,
            leading=10,
            textColor=colors.white,
            alignment=TA_LEFT,
        ),
        "entete_tableau_droite": ParagraphStyle(
            "EnteteTableauDroite",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=8,
            leading=10,
            textColor=colors.white,
            alignment=TA_RIGHT,
        ),
    }


def _creer_document(
    buffer: io.BytesIO,
    *,
    title: str,
    subject: str,
) -> SimpleDocTemplate:
    return SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=29 * mm,
        bottomMargin=19 * mm,
        title=title,
        author=AUTEUR_PDF,
        subject=subject,
        creator=CREATEUR_PDF,
    )


def genererPdfFicheClient(rapport: FicheClientRapport) -> bytes:
    """Génère le PDF 'Fiche Client' avec mise en page en grille structurée."""
    client = rapport.client
    pdf_title = "BankServices — Fiche Client"
    pdf_subject = "Customer Profile Report"

    buffer = io.BytesIO()
    doc = _creer_document(buffer, title=pdf_title, subject=pdf_subject)
    st = _styles()
    largeur_utile = A4[0] - 32 * mm
    elements: list = []

    elements.append(_CarteProfilClient(client, largeur_utile, st))
    elements.append(Spacer(1, 6 * mm))

    elements.append(Paragraph("Synthèse des avoirs", st["titre_section"]))
    elements.append(
        _CartesSyntheseAvoirs(
            rapport.nombre_comptes,
            formater_montant_pdf(rapport.solde_total, rapport.devise),
            largeur_utile,
            negatif=rapport.solde_total < 0,
        )
    )
    elements.append(Spacer(1, 6 * mm))

    elements.append(Paragraph("Comptes bancaires associés", st["titre_section"]))
    if not rapport.comptes:
        table_vide = Table(
            [[_p("Aucun compte bancaire n'est actuellement associé à ce client.", st["cellule"])]],
            colWidths=[largeur_utile],
        )
        table_vide.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), SLATE_BG),
                    ("BOX", (0, 0), (-1, -1), 0.7, BORDER),
                    ("TOPPADDING", (0, 0), (-1, -1), 10),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
                    ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ]
            )
        )
        elements.append(table_vide)
    else:
        entetes = [
            _p("Numéro de compte", st["entete_tableau"]),
            _p("Type de compte", st["entete_tableau"]),
            _p("Découvert autorisé", st["entete_tableau_droite"]),
            _p("Solde actuel", st["entete_tableau_droite"]),
        ]
        lignes_comptes = [entetes]
        for compte in rapport.comptes:
            style_solde = ParagraphStyle(
                "SoldeLigne",
                parent=st["cellule_droite"],
                fontName="Helvetica-Bold",
                textColor=DANGER_INK if compte.solde < 0 else NAVY,
            )
            lignes_comptes.append(
                [
                    _p(compte.numero, st["cellule_gras"]),
                    _p(LIBELLES_TYPE_COMPTE.get(compte.type_compte, compte.type_compte), st["cellule"]),
                    _p(formater_montant_pdf(compte.decouvert_autorise, rapport.devise), st["cellule_droite"]),
                    _p(formater_montant_pdf(compte.solde, rapport.devise), style_solde),
                ]
            )
        lignes_comptes.append(
            [
                _p("Total", st["cellule_gras"]),
                _p(f"{rapport.nombre_comptes} compte(s)", st["cellule_label"]),
                _p("", st["cellule_droite"]),
                _p(
                    formater_montant_pdf(rapport.solde_total, rapport.devise),
                    ParagraphStyle(
                        "TotalCompte",
                        parent=st["cellule_droite"],
                        fontName="Helvetica-Bold",
                        textColor=DANGER_INK if rapport.solde_total < 0 else NAVY,
                    ),
                ),
            ]
        )

        table_comptes = Table(
            lignes_comptes,
            colWidths=[largeur_utile * 0.28, largeur_utile * 0.26, largeur_utile * 0.22, largeur_utile * 0.24],
            repeatRows=1,
        )
        table_comptes.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -2), [colors.white, SLATE_BG]),
                    ("BACKGROUND", (0, -1), (-1, -1), SOFT_BLUE),
                    ("BOX", (0, 0), (-1, -1), 0.7, BORDER),
                    ("INNERGRID", (0, 0), (-1, -1), 0.4, BORDER),
                    ("TOPPADDING", (0, 0), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                    ("LEFTPADDING", (0, 0), (-1, -1), 7),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ]
            )
        )
        elements.append(table_comptes)

    date_gen = formater_date_heure_alger(rapport.date_generation)
    doc.build(
        elements,
        canvasmaker=lambda *a, **kw: _CanvasNumerote(
            *a,
            titre_doc="FICHE CLIENT",
            date_gen_texte=date_gen,
            nom_banque=rapport.banque,
            pdf_title=pdf_title,
            pdf_subject=pdf_subject,
            **kw,
        ),
    )
    return buffer.getvalue()


def genererPdfReleveCompte(releve: ReleveCompteRapport) -> bytes:
    """Génère le PDF 'Relevé de Compte' avec l'identité unifiée BankServices."""
    titulaire = releve.titulaire
    compte = releve.compte
    resume = releve.resume

    pdf_title = f"BankServices — Relevé de Compte {compte.numero}"
    pdf_subject = "Account Statement"

    buffer = io.BytesIO()
    doc = _creer_document(buffer, title=pdf_title, subject=pdf_subject)
    st = _styles()
    largeur_utile = A4[0] - 32 * mm
    elements: list = []

    periode_texte = f"Du {formater_date_fr(releve.date_debut)} au {formater_date_fr(releve.date_fin)}"

    # Informations titulaire & compte
    elements.append(Paragraph(f"Relevé de compte — {periode_texte}", st["titre_section"]))
    info_titulaire = f"{titulaire.nom} {titulaire.prenom} (Client n° {titulaire.id})"
    type_libelle = LIBELLES_TYPE_COMPTE.get(compte.type_compte, compte.type_compte)

    table_entete = Table(
        [
            [
                _p("Titulaire", st["cellule_label"]),
                _p(info_titulaire, st["cellule_gras"]),
                _p("Numéro de compte", st["cellule_label"]),
                _p(compte.numero, st["cellule_gras"]),
            ],
            [
                _p("Type de compte", st["cellule_label"]),
                _p(type_libelle, st["cellule"]),
                _p("Découvert autorisé", st["cellule_label"]),
                _p(formater_montant_pdf(compte.decouvert_autorise, releve.devise), st["cellule"]),
            ],
            [
                _p("Période sélectionnée", st["cellule_label"]),
                _p(periode_texte, st["cellule"]),
                _p("Solde actuel du compte", st["cellule_label"]),
                _p(formater_montant_pdf(compte.solde_actuel, releve.devise), st["cellule_gras"]),
            ],
        ],
        colWidths=[largeur_utile * 0.20, largeur_utile * 0.30, largeur_utile * 0.23, largeur_utile * 0.27],
    )
    table_entete.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), SOFT_BLUE),
                ("BACKGROUND", (2, 0), (2, -1), SOFT_BLUE),
                ("BACKGROUND", (1, 0), (1, -1), colors.white),
                ("BACKGROUND", (3, 0), (3, -1), colors.white),
                ("BOX", (0, 0), (-1, -1), 0.7, BORDER),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, BORDER),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("LEFTPADDING", (0, 0), (-1, -1), 7),
                ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ]
        )
    )
    elements.append(table_entete)
    elements.append(Spacer(1, 5 * mm))

    # Synthèse financière de la période
    elements.append(Paragraph("Synthèse financière de la période", st["titre_section"]))
    style_credit = ParagraphStyle("Credit", parent=st["cellule_droite"], textColor=CREDIT_INK)
    style_debit = ParagraphStyle("Debit", parent=st["cellule_droite"], textColor=DEBIT_INK)
    style_cloture = ParagraphStyle(
        "Cloture",
        parent=st["cellule_droite"],
        fontName="Helvetica-Bold",
        textColor=DANGER_INK if resume.solde_cloture < 0 else NAVY,
    )

    lignes_resume = [
        [
            _p("Solde d'ouverture", st["cellule_label"]),
            _p(formater_montant_pdf(resume.solde_ouverture, releve.devise), st["cellule_droite"]),
            _p("Opérations sur la période", st["cellule_label"]),
            _p(str(resume.nombre_operations), st["cellule_droite"]),
        ],
        [
            _p("Total des dépôts", st["cellule_label"]),
            _p(formater_montant_pdf(resume.total_depots, releve.devise), style_credit),
            _p("Total des retraits", st["cellule_label"]),
            _p(formater_montant_pdf(resume.total_retraits, releve.devise), style_debit),
        ],
        [
            _p("Virements reçus", st["cellule_label"]),
            _p(formater_montant_pdf(resume.total_virements_recus, releve.devise), style_credit),
            _p("Virements émis", st["cellule_label"]),
            _p(formater_montant_pdf(resume.total_virements_emis, releve.devise), style_debit),
        ],
        [
            _p("Total des crédits", st["cellule_gras"]),
            _p(
                formater_montant_pdf(resume.total_credits, releve.devise),
                ParagraphStyle("TotalCredit", parent=style_credit, fontName="Helvetica-Bold"),
            ),
            _p("Total des débits", st["cellule_gras"]),
            _p(
                formater_montant_pdf(resume.total_debits, releve.devise),
                ParagraphStyle("TotalDebit", parent=style_debit, fontName="Helvetica-Bold"),
            ),
        ],
        [
            _p("Solde de clôture", st["cellule_gras"]),
            _p(formater_montant_pdf(resume.solde_cloture, releve.devise), style_cloture),
            _p("", st["cellule"]),
            _p("", st["cellule_droite"]),
        ],
    ]
    table_resume = Table(
        lignes_resume,
        colWidths=[largeur_utile * 0.23, largeur_utile * 0.27, largeur_utile * 0.23, largeur_utile * 0.27],
    )
    table_resume.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -2), colors.white),
                ("BACKGROUND", (0, 0), (0, -2), SOFT_BLUE),
                ("BACKGROUND", (2, 0), (2, -2), SOFT_BLUE),
                ("BACKGROUND", (0, -1), (-1, -1), SOFT_BLUE),
                ("SPAN", (1, -1), (3, -1)),
                ("BOX", (0, 0), (-1, -1), 0.7, BORDER),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, BORDER),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("LEFTPADDING", (0, 0), (-1, -1), 7),
                ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ]
        )
    )
    elements.append(table_resume)
    elements.append(Spacer(1, 5 * mm))

    # Détail des opérations
    elements.append(Paragraph("Détail chronologique des opérations", st["titre_section"]))
    if not releve.operations:
        table_vide = Table(
            [[_p("Aucune opération enregistrée sur la période sélectionnée.", st["cellule"])]],
            colWidths=[largeur_utile],
        )
        table_vide.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), SLATE_BG),
                    ("BOX", (0, 0), (-1, -1), 0.7, BORDER),
                    ("TOPPADDING", (0, 0), (-1, -1), 10),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
                    ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ]
            )
        )
        elements.append(table_vide)
    else:
        entetes_ops = [
            _p("Date (Algérie)", st["entete_tableau"]),
            _p("Réf.", st["entete_tableau"]),
            _p("Opération", st["entete_tableau"]),
            _p("Débit", st["entete_tableau_droite"]),
            _p("Crédit", st["entete_tableau_droite"]),
            _p("Solde après", st["entete_tableau_droite"]),
        ]
        lignes_ops = [entetes_ops]
        for op in releve.operations:
            debit_txt = formater_montant_pdf(op.debit, releve.devise) if op.debit is not None else "—"
            credit_txt = formater_montant_pdf(op.credit, releve.devise) if op.credit is not None else "—"
            style_solde_op = ParagraphStyle(
                "SoldeOp",
                parent=st["cellule_droite"],
                fontName="Helvetica-Bold",
                textColor=DANGER_INK if op.solde_apres < 0 else INK,
            )
            lignes_ops.append(
                [
                    _p(formater_date_heure_alger(op.date_operation), st["cellule"]),
                    _p(op.reference, st["cellule_label"]),
                    _p(op.libelle, st["cellule"]),
                    _p(debit_txt, style_debit if op.debit is not None else st["cellule_droite"]),
                    _p(credit_txt, style_credit if op.credit is not None else st["cellule_droite"]),
                    _p(formater_montant_pdf(op.solde_apres, releve.devise), style_solde_op),
                ]
            )

        table_ops = Table(
            lignes_ops,
            colWidths=[
                largeur_utile * 0.19,
                largeur_utile * 0.09,
                largeur_utile * 0.19,
                largeur_utile * 0.17,
                largeur_utile * 0.17,
                largeur_utile * 0.19,
            ],
            repeatRows=1,
        )
        table_ops.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, SLATE_BG]),
                    ("BOX", (0, 0), (-1, -1), 0.7, BORDER),
                    ("INNERGRID", (0, 0), (-1, -1), 0.4, BORDER),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                    ("LEFTPADDING", (0, 0), (-1, -1), 5),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ]
            )
        )
        elements.append(table_ops)

    date_gen = formater_date_heure_alger(releve.date_generation)
    doc.build(
        elements,
        canvasmaker=lambda *a, **kw: _CanvasNumerote(
            *a,
            titre_doc=f"RELEVÉ DE COMPTE · {compte.numero}",
            date_gen_texte=date_gen,
            nom_banque=releve.banque,
            pdf_title=pdf_title,
            pdf_subject=pdf_subject,
            **kw,
        ),
    )
    return buffer.getvalue()

# -*- coding: utf-8 -*-
"""Génère le classeur Excel du clausier à partir du Markdown, en français ou en anglais.

Français : dist/excel/Clausier-Numerique-Responsable-V2.xlsx. Anglais :
dist/excel/Sustainable-IT-Procurement-Clause-Book-V2.xlsx, généré seulement quand la
traduction est complète (aucun texte manquant ni périmé, voir scripts/traduction.py) :
le fichier circule hors du site, il ne doit pas mêler les deux langues. Noms de feuilles,
en-têtes et textes fixes : data/i18n/<lang>.yml, clé « excel ».

Le classeur reprend le modèle du classeur de préparation de Paul Saulnier (colonnes
Critère, Commentaire, Exigences, Livrables, Questions, Niveau 1, Niveau 2, Segment,
Sous segment, Phase ; tableaux structurés ; lexique catégorisé) et ajoute :
identifiants, sélection des clauses, regroupement automatique des clauses retenues,
références et crédits.

Fonctions Excel utilisées : IF, COUNTIF, INDEX, MATCH, IFERROR (Excel 2007 et suivants,
LibreOffice Calc). Aucune macro.

Le fichier est reproductible : deux générations à partir du même contenu donnent le
même fichier, octet pour octet.

Usage : python scripts/build_excel.py [--lang fr|en] [--force] [--selection ID,ID,...] [--out chemin]
        --selection pré-coche des clauses (tests) ; --force génère l'anglais incomplet (essai).
"""
import argparse
import io
import re
import sys
import zipfile
from datetime import datetime
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.table import Table, TableStyleInfo

sys.path.insert(0, str(Path(__file__).parent))
import clausier  # noqa: E402

ROOT = clausier.ROOT
DIST = ROOT / "dist/excel"
FIXED_DATE = datetime(2026, 8, 1)  # date fixe : fichier reproductible

FONT = "Arial"
BLEU = "194F6E"      # bleu INR (institutnr.org, --ascension-blue)
ENCRE = "173B4F"
SAISIE = "FFF2CC"    # cellules à remplir par l'utilisateur
F_BASE = Font(name=FONT, size=10)
F_BOLD = Font(name=FONT, size=10, bold=True)
F_TITLE = Font(name=FONT, size=16, bold=True, color=BLEU)
F_H2 = Font(name=FONT, size=12, bold=True, color=ENCRE)
F_LINK = Font(name=FONT, size=10, color="0563C1", underline="single")
WRAP = Alignment(wrap_text=True, vertical="top")
THIN = Border(bottom=Side(style="thin", color="D8E3E6"))

MARQUE = "¶"   # remplace les sauts de ligne dans la feuille Données (voir sheet_donnees)
CHAMPS = ["commentaire", "exigences", "livrables", "questions", "niveau_1", "niveau_2", "note_adaptation"]


class TraductionIncomplete(Exception):
    """Classeur traduit demandé alors que des textes manquent ou sont périmés."""


def cite_feuille(nom):
    """Nom de feuille tel qu'il s'écrit dans une formule : entre apostrophes, apostrophes doublées."""
    return "'" + nom.replace("'", "''") + "'"


def cles_manquantes(ref, autre, pre=""):
    """Clés (pointées) de ref absentes de autre, listes comprises (même longueur attendue)."""
    out = []
    for k, v in ref.items():
        if k not in autre:
            out.append(pre + k)
        elif isinstance(v, dict):
            out += cles_manquantes(v, autre[k] if isinstance(autre[k], dict) else {}, f"{pre}{k}.")
        elif isinstance(v, list) and (not isinstance(autre[k], list) or len(autre[k]) != len(v)):
            out.append(pre + k)
    return out


def exiger_traduction(lang):
    """Lève TraductionIncomplete si un texte de la langue manque ou est périmé.

    Commun au classeur et au PDF : fichiers figés qui circulent hors du site."""
    import traduction
    if not traduction.complete(lang):
        e = traduction.etat(lang)
        raise TraductionIncomplete(
            f"traduction {lang} incomplète : {len(e['manquantes'])} texte(s) manquant(s), "
            f"{len(e['perimees'])} périmé(s) ; voir docs/audit/rapport-traduction.md")


def sortie(lang="fr"):
    """Chemin par défaut du classeur d'une langue."""
    return DIST / clausier.load_yaml(f"i18n/{lang}.yml")["excel"]["fichier"]


class Classeur:
    def __init__(self, lang="fr"):
        self.lang = lang
        self.x = clausier.load_yaml(f"i18n/{lang}.yml")["excel"]
        self.f = self.x["feuilles"]
        col = self.x["colonnes"]
        # la colonne « note d'adaptation » n'existe que dans les langues traduites
        adapt = [(col["note_adaptation"], "note_adaptation", 45)] if lang != "fr" else []
        self.cat_cols = ([(col["id"], "id", 11), (col["critere"], "critere", 30),
                          (col["commentaire"], "commentaire", 40), (col["exigences"], "exigences", 45),
                          (col["livrables"], "livrables", 40), (col["questions"], "questions", 50),
                          (col["niveau_1"], "niveau_1", 45), (col["niveau_2"], "niveau_2", 45)] + adapt
                         + [(col["segment"], "segment", 15), (col["sous_segment"], "sous_segment", 22),
                            (col["phase"], "phase", 13), (col["section"], "section", 9),
                            (col["page"], "page", 9)])
        self.sel_cols = [(col["id"], 11), (col["segment"], 15), (col["sous_segment"], 24),
                         (col["phase"], 13), (col["clause"], 60), (col["retenir"], 10), (col["rang"], 7)]
        self.ret_cols = ([(col["numero"], None, 5)] + [c for c in self.cat_cols
                         if c[1] not in ("sous_segment", "section", "page")])

    def rows_for(self, clauses):
        segs = clausier.load_yaml("segments.yml", self.lang)
        # titres de rubriques -> champ, français compris (clause servie en repli : essai --force)
        champ_of = {r["titre"]: r["champ"] for lg in dict.fromkeys(("fr", self.lang))
                    for r in clausier.load_yaml("colonnes.yml", lg)["rubriques"]}
        seg_by = {s["slug"]: s for s in segs["segments"]}
        phases = segs["phases"]
        titles = [c["titre"] for c in clauses]
        out = []
        for c in clauses:
            seg = seg_by[c["segment"]]
            sous = {s["slug"]: s["libelle"] for s in seg["sous_segments"]}.get(c["sous_segment"], "")
            vals = {k: "" for k in CHAMPS}
            for titre, md in c.rubriques:
                vals[champ_of[titre]] = clausier.md_to_plain(md, c.notes)
            libelle = c["titre"]
            if titles.count(c["titre"]) > 1 and vals["commentaire"] and len(vals["commentaire"]) <= 70:
                libelle = f"{c['titre']} — {vals['commentaire']}"
            out.append({
                "id": c.id, "segment": seg["libelle_excel"], "sous_segment": sous,
                "phase": phases[c["phase"]]["libelle_excel"], "critere": c["titre"],
                "libelle": libelle, "section": c["section"],
                "page": (c["source"] or {}).get("page_pdf") or "", **vals,
            })
        return out

    def sheet_presentation(self, wb, meta, n):
        p = self.x["presentation"]
        ws = wb.active
        ws.title = self.f["presentation"]
        widths(ws, [110])
        r = text_block(ws, 1, p["titre"].format(titre=meta["titre"], version=meta["version"]), F_TITLE, 26)
        if clausier.bandeau_travaux(self.lang):   # data/langues.yml : traduction en cours de relecture
            travaux = clausier.load_yaml(f"i18n/{self.lang}.yml")["bandeau"]["travaux"]
            r = text_block(ws, r, travaux.format(lien=meta["contact"]["propositions"]), F_BOLD, height=30)
        r = text_block(ws, r, p["coordination"].format(editeurs=p["et"].join(meta["editeurs"]), n=n), F_BOLD)
        r += 1
        r = text_block(ws, r, p["h_presentation"], F_H2)
        for para in p["paragraphes"]:
            r = text_block(ws, r, para, height=42)
        r += 1
        r = text_block(ws, r, p["h_mode"], F_H2)
        noms = dict(self.f, oui=self.x["oui"], retenir=self.x["colonnes"]["retenir"])
        for para in p["mode"]:
            r = text_block(ws, r, para.format_map(noms), height=30)
        r += 1
        r = text_block(ws, r, p["h_licence"], F_H2)
        r = text_block(ws, r, p["licence"].format(mention=meta["licence_contenu"]["mention"]), height=30)
        r = text_block(ws, r, p["citer"].format(attribution=meta["licence_contenu"]["attribution"]), F_BOLD, height=30)
        r = text_block(ws, r, p["propositions"].format(contact=meta["contact"]["propositions"]))
        r += 1
        r = text_block(ws, r, p["credits"].format(credits=self.f["credits"]), F_BOLD)
        text_block(ws, r, p["genere"], Font(name=FONT, size=9, italic=True, color="55707E"))

    def sheet_catalogue(self, wb, rows):
        cols = self.cat_cols
        ws = wb.create_sheet(self.f["catalogue"])
        for j, (h, _, _) in enumerate(cols, start=1):
            ws.cell(1, j, h)
        style_header(ws, 1, len(cols))
        for i, row in enumerate(rows, start=2):
            for j, (_, key, _) in enumerate(cols, start=1):
                cell = ws.cell(i, j, row[key])
                cell.font = F_BOLD if key in ("id", "critere") else F_BASE
                cell.alignment = WRAP
        widths(ws, [w for _, _, w in cols])
        ws.freeze_panes = "C2"
        add_table(ws, self.x["tableaux"]["catalogue"], f"A1:{get_column_letter(len(cols))}{len(rows) + 1}")

    def sheet_selection(self, wb, rows, preselect):
        s, oui, non = self.x["selection"], self.x["oui"], self.x["non"]
        retenir = self.x["colonnes"]["retenir"]
        ws = wb.create_sheet(self.f["selection"])
        n = len(rows)
        last = n + 3
        ws["A1"] = s["consigne"].format(oui=oui, retenir=retenir)
        ws["A1"].font = F_BOLD
        ws["A2"] = s["compte"]
        ws["A2"].font = F_BOLD
        ws["C2"] = f'=COUNTIF(F4:F{last},"{oui}")'
        ws["C2"].font = F_BOLD
        for j, (h, _) in enumerate(self.sel_cols, start=1):
            ws.cell(3, j, h)
        style_header(ws, 3, len(self.sel_cols))
        dv = DataValidation(type="list", formula1=f'"{oui},{non}"', allow_blank=True,
                            promptTitle=s["aide_titre"],
                            prompt=s["aide"].format(oui=oui, retenues=self.f["retenues"]),
                            showInputMessage=True)
        ws.add_data_validation(dv)
        for i, row in enumerate(rows, start=4):
            vals = [row["id"], row["segment"], row["sous_segment"], row["phase"], row["libelle"]]
            for j, v in enumerate(vals, start=1):
                ws.cell(i, j, v).font = F_BOLD if j == 1 else F_BASE
                ws.cell(i, j).alignment = WRAP
            sel = ws.cell(i, 6, oui if row["id"] in preselect else None)
            sel.fill = PatternFill("solid", fgColor=SAISIE)
            sel.font = F_BOLD
            sel.alignment = Alignment(horizontal="center", vertical="top")
            rank = ws.cell(i, 7, f'=IF(F{i}="{oui}",COUNTIF(F$4:F{i},"{oui}"),"")')
            rank.font = Font(name=FONT, size=9, color="55707E")
        dv.add(f"F4:F{last}")
        widths(ws, [w for _, w in self.sel_cols])
        ws.freeze_panes = "B4"
        add_table(ws, self.x["tableaux"]["selection"], f"A3:G{last}")

    def sheet_donnees(self, wb, rows):
        """Copie masquée du catalogue, sauts de ligne remplacés par MARQUE.

        LibreOffice perd les sauts de ligne d'un texte renvoyé par INDEX. La feuille des clauses
        retenues lit donc cette copie et rétablit les sauts avec SUBSTITUTE(…;MARQUE;CHAR(10)),
        ce qui fonctionne sous Excel comme sous LibreOffice.
        """
        ws = wb.create_sheet(self.f["donnees"])
        for j, (h, _, _) in enumerate(self.cat_cols, start=1):
            ws.cell(1, j, h)
        for i, row in enumerate(rows, start=2):
            for j, (_, key, _) in enumerate(self.cat_cols, start=1):
                v = row[key]
                ws.cell(i, j, v.replace("\n", MARQUE) if isinstance(v, str) else v)
        ws.sheet_state = "hidden"

    def sheet_retenues(self, wb, n):
        ws = wb.create_sheet(self.f["retenues"])
        cat_col = {key: get_column_letter(j) for j, (_, key, _) in enumerate(self.cat_cols, start=1)}
        sel_last = n + 3
        cat_last = n + 1
        ws["A1"] = self.x["retenues"]["consigne"].format(selection=self.f["selection"])
        ws["A1"].font = F_BOLD
        for j, (h, _, _) in enumerate(self.ret_cols, start=1):
            ws.cell(2, j, h)
        style_header(ws, 2, len(self.ret_cols))
        q_sel, q_cat = cite_feuille(self.f["selection"]), cite_feuille(self.f["donnees"])
        for k in range(1, n + 1):
            i = k + 2
            ws.cell(i, 1, f'=IF(B{i}="","",{k})')
            ws.cell(i, 2, f'=IFERROR(INDEX({q_sel}!$A$4:$A${sel_last},'
                          f'MATCH({k},{q_sel}!$G$4:$G${sel_last},0)),"")')
            for j, (_, key, _) in enumerate(self.ret_cols[2:], start=3):
                col = cat_col[key]
                ws.cell(i, j, f'=IF($B{i}="","",SUBSTITUTE(INDEX({q_cat}!${col}$2:${col}${cat_last},'
                              f'MATCH($B{i},{q_cat}!$A$2:$A${cat_last},0))&"","{MARQUE}",CHAR(10)))')
            for j in range(1, len(self.ret_cols) + 1):
                ws.cell(i, j).font = F_BOLD if j in (2, 3) else F_BASE
                ws.cell(i, j).alignment = WRAP
        widths(ws, [w for _, _, w in self.ret_cols])
        ws.freeze_panes = "D3"

    def sheet_lexique(self, wb):
        col = self.x["colonnes"]
        lex = clausier.load_yaml("lexique.yml", self.lang)
        ws = wb.create_sheet(self.f["lexique"])
        ws["A1"] = lex["introduction"]
        ws["A1"].font = F_BASE
        ws["A1"].alignment = WRAP
        ws.merge_cells("A1:C1")
        ws.row_dimensions[1].height = 30
        for j, h in enumerate([col["terme"], col["definition"], col["categorie"]], start=1):
            ws.cell(3, j, h)
        style_header(ws, 3, 3)
        for i, t in enumerate(lex["termes"], start=4):
            for j, v in enumerate([t["terme"], t["definition"], t["categorie"]], start=1):
                ws.cell(i, j, clausier.md_to_plain(v or "")).font = F_BOLD if j == 1 else F_BASE
                ws.cell(i, j).alignment = WRAP
        widths(ws, [38, 90, 36])
        ws.freeze_panes = "A4"
        add_table(ws, self.x["tableaux"]["lexique"], f"A3:C{len(lex['termes']) + 3}")

    def sheet_references(self, wb):
        col = self.x["colonnes"]
        refs = clausier.load_yaml("references.yml", self.lang)["references"]
        ws = wb.create_sheet(self.f["references"])
        ws["A1"] = self.x["references"]["intro"]
        ws["A1"].font = F_BOLD
        for j, h in enumerate([col["reference"], col["adresse"]], start=1):
            ws.cell(3, j, h)
        style_header(ws, 3, 2)
        for i, ref in enumerate(refs, start=4):
            ws.cell(i, 1, ref["titre"]).font = F_BASE
            ws.cell(i, 1).alignment = WRAP
            link = ws.cell(i, 2, ref["url"])
            link.hyperlink = ref["url"]
            link.font = F_LINK
            link.alignment = WRAP
        widths(ws, [70, 80])
        add_table(ws, self.x["tableaux"]["references"], f"A3:B{len(refs) + 3}")

    def sheet_credits(self, wb, meta):
        c = self.x["credits"]
        et = self.x["presentation"]["et"]
        ws = wb.create_sheet(self.f["credits"])
        widths(ws, [110])
        _, remerciements, _ = clausier.load_page_lang("pages", "remerciements", self.lang)
        r = text_block(ws, 1, c["titre"], F_TITLE, 24)
        r = text_block(ws, r, c["h_classeur"], F_H2)
        r = text_block(ws, r, c["saulnier"], height=42)
        r += 1
        r = text_block(ws, r, c["h_v2"], F_H2)
        r = text_block(ws, r, c["coordination"].format(editeurs=et.join(meta["editeurs"])))
        r = text_block(ws, r, c["pilotage"].format(pilotage=c["sep_pilotage"].join(meta["pilotage"])), height=30)
        r += 1
        r = text_block(ws, r, c["h_remerciements"], F_H2)
        for line in remerciements.split("\n\n"):
            r = text_block(ws, r, clausier.md_to_plain(line))
        r += 1
        r = text_block(ws, r, c["h_licence"], F_H2)
        r = text_block(ws, r, meta["licence_contenu"]["mention"] + " " + meta["licence_contenu"]["url"], height=30)
        text_block(ws, r, c["citer"].format(attribution=meta["licence_contenu"]["attribution"]), F_BOLD, height=30)

    def print_setup(self, wb):
        """Impression : paysage A4, ajusté à la largeur, ligne d'en-tête répétée."""
        f = self.f
        titles = {f["catalogue"]: "1:1", f["selection"]: "3:3", f["retenues"]: "2:2",
                  f["lexique"]: "3:3", f["references"]: "3:3"}
        for ws in wb.worksheets:
            ws.page_setup.orientation = "landscape" if ws.title in (f["catalogue"], f["retenues"]) else "portrait"
            ws.page_setup.paperSize = ws.PAPERSIZE_A4
            ws.page_setup.fitToWidth = 1
            ws.page_setup.fitToHeight = 0
            ws.sheet_properties.pageSetUpPr.fitToPage = True
            ws.page_margins.left = ws.page_margins.right = 0.4
            if ws.title in titles:
                ws.print_title_rows = titles[ws.title]
            ws.oddFooter.center.text = self.x["pied"]


def style_header(ws, row, ncols):
    for col in range(1, ncols + 1):
        cell = ws.cell(row, col)
        cell.font = Font(name=FONT, size=10, bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor=BLEU)
        cell.alignment = Alignment(wrap_text=True, vertical="center")


def add_table(ws, name, ref):
    t = Table(displayName=name, ref=ref)
    t.tableStyleInfo = TableStyleInfo(name="TableStyleLight9", showRowStripes=True)
    ws.add_table(t)


def widths(ws, values):
    for i, w in enumerate(values, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w


def text_block(ws, row, text, font=F_BASE, height=None):
    ws.cell(row, 1, text).font = font
    ws.cell(row, 1).alignment = WRAP
    if height:
        ws.row_dimensions[row].height = height
    return row + 1


def build(out=None, preselect=(), lang="fr", force=False):
    """Écrit le classeur d'une langue ; renvoie (chemin, nombre de clauses).

    Langue traduite : lève TraductionIncomplete si un texte manque ou est périmé, sauf force."""
    if lang != "fr":
        # libellés du classeur : chaque clé française doit exister dans la langue (même --force)
        manque = cles_manquantes(clausier.load_yaml("i18n/fr.yml")["excel"],
                                 clausier.load_yaml(f"i18n/{lang}.yml").get("excel", {}))
        manque = [k for k in manque if k != "colonnes.note_adaptation"]
        if manque:
            raise TraductionIncomplete(f"libellés {lang} du classeur manquants (data/i18n/{lang}.yml, "
                                       f"clé excel) : {', '.join(manque)}")
    if lang != "fr" and not force:
        exiger_traduction(lang)
    out = Path(out) if out else sortie(lang)
    cl = Classeur(lang)
    meta = clausier.load_yaml("metadata.yml", lang)
    clauses = clausier.published(clausier.load_clauses(lang=lang))
    rows = cl.rows_for(clauses)
    wb = Workbook()
    cl.sheet_presentation(wb, meta, len(rows))
    cl.sheet_catalogue(wb, rows)
    cl.sheet_selection(wb, rows, set(preselect))
    cl.sheet_retenues(wb, len(rows))
    cl.sheet_lexique(wb)
    cl.sheet_references(wb)
    cl.sheet_credits(wb, meta)
    cl.sheet_donnees(wb, rows)
    cl.print_setup(wb)
    p = wb.properties
    p.title = f"{meta['titre']} V{meta['version']}"
    p.creator = "Institut du Numérique Responsable (INR)"
    p.lastModifiedBy = None
    p.description = cl.x["proprietes"]["description"]
    p.keywords = cl.x["proprietes"]["mots_cles"]
    p.created = p.modified = FIXED_DATE
    buf = io.BytesIO()
    wb.save(buf)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(_normalize_zip(buf.getvalue()))
    return out, len(rows)


def _normalize_zip(data):
    """Dates fixes dans l'archive : même contenu, même fichier."""
    src = zipfile.ZipFile(io.BytesIO(data))
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as dst:
        for info in src.infolist():
            z = zipfile.ZipInfo(info.filename, date_time=(2026, 8, 1, 0, 0, 0))
            z.compress_type = zipfile.ZIP_DEFLATED
            data = src.read(info.filename)
            if info.filename == "docProps/core.xml":
                # openpyxl impose la date d'enregistrement : on la fixe
                data = re.sub(rb"(<dcterms:modified[^>]*>)[^<]*", rb"\g<1>2026-08-01T00:00:00Z", data)
            dst.writestr(z, data)
    return buf.getvalue()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--lang", default="fr", choices=clausier.LANGUES)
    ap.add_argument("--force", action="store_true", help="langue traduite incomplète : générer quand même")
    ap.add_argument("--selection", default="")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    try:
        path, n = build(a.out, [x for x in a.selection.split(",") if x], lang=a.lang, force=a.force)
    except TraductionIncomplete as e:
        sys.exit(str(e))
    print(f"{n} clauses -> {path.relative_to(ROOT) if path.is_relative_to(ROOT) else path}")

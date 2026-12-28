# -*- coding: utf-8 -*-
"""Génère le document Word du clausier : un tableau par clause, à copier dans un CCTP ou un RFP.

Format proposé par Damien Vouzellaud (Groupe EDF) : clauses regroupées par thématique et par
phase, sommaire cliquable, criticité à renseigner en tête de chaque clause. Les textes
viennent du Markdown et sont ceux du classeur Excel (Classeur.rows_for).

Comme le classeur, le fichier est réservé aux adhérents, reproductible octet pour octet, et
refusé tant que la traduction de la langue est incomplète. Noms de fichiers et textes
fixes : data/i18n/<lang>.yml, clé « word ».

Usage : python scripts/build_word.py [--lang fr|en|nl] [--force] [--out chemin]
"""
import argparse
import io
import sys
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.opc.constants import RELATIONSHIP_TYPE
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

sys.path.insert(0, str(Path(__file__).parent))
import build_excel  # noqa: E402
import clausier  # noqa: E402

ROOT = clausier.ROOT
DIST = ROOT / "dist/word"
LOCALES = {"fr": "fr-FR", "en": "en-GB", "nl": "nl-BE", "de": "de-DE"}
LARGEURS = (Cm(4.5), Cm(12.5))
# deux blocs par clause : ce que l'on demande, puis ce que l'on attend en réponse
BLOCS = (("exigences", "questions", "commentaire"),
         ("livrables", "niveau_1", "niveau_2", "note_adaptation"))


def sortie(lang="fr"):
    """Chemin par défaut du document d'une langue."""
    return DIST / clausier.load_yaml(f"i18n/{lang}.yml")["word"]["fichier"]


def element(nom, **attributs):
    e = OxmlElement(nom)
    for k, v in attributs.items():
        e.set(qn(f"w:{k}"), v)
    return e


def lien(par, texte, url=None, ancre=None):
    """Lien vers une adresse (url) ou vers un signet du document (ancre)."""
    h = element("w:hyperlink")
    if url:
        h.set(qn("r:id"), par.part.relate_to(url, RELATIONSHIP_TYPE.HYPERLINK, is_external=True))
    else:
        h.set(qn("w:anchor"), ancre)
    run = par.add_run(texte)
    run.font.color.rgb = RGBColor.from_string("0563C1")
    run.font.underline = True
    h.append(run._r)
    par._p.append(h)


def regler_styles(doc, lang):
    for nom, taille, avant, apres in (("Normal", 10, 0, 4), ("Title", 20, 0, 6), ("Heading 1", 15, 18, 6),
                                      ("Heading 2", 12, 14, 6), ("List Bullet", 10, 0, 2)):
        st = doc.styles[nom]
        st.font.name, st.font.size = build_excel.FONT, Pt(taille)
        fonts = st.element.rPr.rFonts
        for att in ("asciiTheme", "hAnsiTheme", "eastAsiaTheme", "cstheme"):   # le thème l'emporterait
            fonts.attrib.pop(qn(f"w:{att}"), None)
        st.paragraph_format.space_before, st.paragraph_format.space_after = Pt(avant), Pt(apres)
        if nom in ("Title", "Heading 1", "Heading 2"):
            st.font.color.rgb = RGBColor.from_string(build_excel.BLEU)
    for e in doc.styles.element.iter(qn("w:lang")):
        e.set(qn("w:val"), LOCALES[lang])


def ecrire_texte(cellule, texte):
    """Texte brut d'une rubrique : les lignes « • » deviennent de vraies listes Word."""
    for ligne in texte.split("\n"):
        if ligne.strip():
            puce = ligne.lstrip().startswith("• ")
            cellule.add_paragraph(ligne.strip().removeprefix("• "), "List Bullet" if puce else None)


def table_clause(doc, row, noms, criticite):
    blocs = [[c for c in bloc if row.get(c)] for bloc in BLOCS]
    blocs = [b for b in blocs if b]
    t = doc.add_table(rows=1 + len(blocs), cols=2, style="Table Grid")
    t.autofit = False
    marges = element("w:tblCellMar")
    for cote in ("top", "bottom"):
        marges.append(element(f"w:{cote}", w="60", type="dxa"))
    t._tbl.tblPr.find(qn("w:tblLook")).addprevious(marges)   # ordre imposé par le schéma
    for col, largeur in zip(t.columns, LARGEURS):
        col.width = largeur
    for cell, texte, largeur in zip(t.rows[0].cells, (f"{criticite} {row['id']}", row["critere"]), LARGEURS):
        cell.width = largeur
        cell._tc.get_or_add_tcPr().append(element("w:shd", val="clear", color="auto", fill="DCE9F0"))
        p = cell.paragraphs[0]
        p.add_run(texte).bold = True
        p.paragraph_format.keep_with_next = True
    trpr = t.rows[0]._tr.get_or_add_trPr()
    trpr.append(element("w:cantSplit"))
    trpr.append(element("w:tblHeader"))   # en-tête répété si la clause passe à la page suivante
    for ligne, champs in zip(t.rows[1:], blocs):
        cell = ligne.cells[0].merge(ligne.cells[1])
        for i, champ in enumerate(champs):
            p = cell.paragraphs[0] if i == 0 else cell.add_paragraph()
            p.add_run(noms[champ]).bold = True
            p.paragraph_format.keep_with_next = True
            ecrire_texte(cell, row[champ])
    doc.add_paragraph()   # sépare les tableaux, que Word fusionnerait


def thematiques(clauses, rows, lang):
    """[(segment, [(titre, lignes)])] : segment, puis sous-segment et phase, dans l'ordre du V2."""
    segs = clausier.load_yaml("segments.yml", lang)
    noms = {s["slug"]: f"{s['numero']}. {s['libelle']}" for s in segs["segments"]}
    out = {}
    for c, row in zip(clauses, rows):
        titre = segs["phases"][c["phase"]]["libelle"]
        if row["sous_segment"]:
            titre = f"{row['sous_segment'].strip('- ')}{' : ' if lang == 'fr' else ': '}{titre}"
        out.setdefault(noms[c["segment"]], {}).setdefault(titre, []).append(row)
    return [(seg, list(groupes.items())) for seg, groupes in out.items()]


def pied(doc, texte):
    p = doc.sections[0].footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run(texte + " ")
    champ = element("w:fldSimple", instr="PAGE")
    champ.append(p.add_run("1")._r)
    p._p.append(champ)


def build(out=None, lang="fr", force=False):
    """Écrit le document d'une langue ; renvoie (chemin, nombre de clauses).

    Langue traduite : lève TraductionIncomplete si un texte manque ou est périmé, sauf force."""
    if lang != "fr" and not force:
        build_excel.exiger_traduction(lang)
    out = Path(out) if out else sortie(lang)
    i18n = clausier.load_yaml(f"i18n/{lang}.yml")
    w, x = i18n["word"], i18n["excel"]
    meta = clausier.load_yaml("metadata.yml", lang)
    lic = meta["licence_contenu"]
    clauses = clausier.published(clausier.load_clauses(lang=lang))
    rows = build_excel.Classeur(lang).rows_for(clauses)
    themes = thematiques(clauses, rows, lang)

    doc = Document()
    regler_styles(doc, lang)
    doc.settings.element.find(qn("w:zoom")).set(qn("w:percent"), "100")   # absent du modèle python-docx, exigé par le schéma
    s = doc.sections[0]
    s.page_width, s.page_height = Cm(21), Cm(29.7)
    s.left_margin = s.right_margin = s.top_margin = s.bottom_margin = Cm(2)
    pied(doc, w["pied"].format(titre=meta["titre"], version=meta["version"], licence=lic["court"]))

    doc.add_paragraph(f"{meta['titre']} V{meta['version']}", "Title")
    doc.add_paragraph().add_run(w["sous_titre"].format(n=len(rows))).bold = True
    if clausier.bandeau_travaux(lang):   # traduction en cours de relecture (data/langues.yml)
        doc.add_paragraph().add_run(
            i18n["bandeau"]["travaux"].format(lien=meta["contact"]["propositions"])).bold = True
    doc.add_paragraph(w["h_mode"], "Heading 1")
    for ligne in w["mode"]:
        doc.add_paragraph(ligne.format(criticite=w["criticite"]))
    for niveau in w["niveaux"]:
        doc.add_paragraph(niveau, "List Bullet")
    lien(doc.add_paragraph(w["lexique"] + " "),
         f"{meta['liens']['site']}{'' if lang == 'fr' else lang + '/'}lexique/",
         url=f"{meta['liens']['site']}{'' if lang == 'fr' else lang + '/'}lexique/")

    doc.add_paragraph(w["h_sommaire"], "Heading 1")
    n = 0
    for segment, groupes in themes:
        p = doc.add_paragraph()
        p.add_run(segment).bold = True
        p.paragraph_format.keep_with_next = True
        for titre, lignes in groupes:
            n += 1
            lien(doc.add_paragraph(style="List Bullet"), f"{titre} ({len(lignes)})", ancre=f"theme_{n}")

    n = 0
    for segment, groupes in themes:
        doc.add_paragraph(segment, "Heading 1").paragraph_format.page_break_before = True
        for titre, lignes in groupes:
            n += 1
            h = doc.add_paragraph(titre, "Heading 2")
            h._p.insert(1, element("w:bookmarkStart", id=str(n), name=f"theme_{n}"))
            h._p.append(element("w:bookmarkEnd", id=str(n)))
            for row in lignes:
                table_clause(doc, row, x["colonnes"], w["criticite"])

    doc.add_paragraph(w["h_credits"], "Heading 1").paragraph_format.page_break_before = True
    for texte in (w["vouzellaud"], x["credits"]["coordination"].format(editeurs=x["presentation"]["et"].join(meta["editeurs"])),
                  x["presentation"]["licence"].format(mention=lic["mention"]),
                  x["presentation"]["citer"].format(attribution=lic["attribution"]),
                  x["presentation"]["propositions"].format(contact=meta["contact"]["propositions"])):
        doc.add_paragraph(texte)

    p = doc.core_properties
    p.title = f"{meta['titre']} V{meta['version']}"
    p.author = p.last_modified_by = "Institut du Numérique Responsable (INR)"
    p.comments = w["description"]
    p.keywords = x["proprietes"]["mots_cles"]
    p.language = LOCALES[lang]
    p.created = p.modified = build_excel.FIXED_DATE
    buf = io.BytesIO()
    doc.save(buf)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(build_excel._normalize_zip(buf.getvalue()))
    return out, len(rows)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--lang", default="fr", choices=clausier.LANGUES)
    ap.add_argument("--force", action="store_true", help="langue traduite incomplète : générer quand même")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    try:
        chemin, total = build(a.out, a.lang, a.force)
    except build_excel.TraductionIncomplete as e:
        sys.exit(str(e))
    print(f"{total} clauses -> {chemin.relative_to(ROOT) if chemin.is_relative_to(ROOT) else chemin}")

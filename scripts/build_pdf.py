# -*- coding: utf-8 -*-
"""Génère le PDF anglais du clausier (dist/pdf/) à partir du Markdown, avec WeasyPrint.

Toute langue traduite (--lang, anglais par défaut) : le PDF français reste le document V2 d'origine,
à la mention de licence près (sources/diffusion/), qu'on ne régénère pas. Comme le classeur, le PDF circule hors du
site : il n'est généré que lorsque la traduction est complète (--force pour un essai).

Mise en page : site/print/gabarit.html et site/print/print.css (A4, couverture, sommaire
paginé par target-counter, un chapitre par segment, une table par clause). Police libre
Carlito (OFL), embarquée : site/print/polices/. PDF balisé (PDF/UA-1), langue déclarée,
signets par chapitre.

Usage : python scripts/build_pdf.py [--lang en|nl|de] [--out chemin] [--force]
"""
import argparse
import html
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import build_excel  # noqa: E402
import clausier  # noqa: E402
from build_site import PDF_V2, md, prefixe  # noqa: E402

ROOT = clausier.ROOT
PRINT = ROOT / "site/print"

esc = html.escape


def sans_p(rendu):
    """HTML d'un paragraphe unique sans sa balise <p> (définitions, notes)."""
    m = re.fullmatch(r"<p>(.*)</p>", rendu.strip(), re.S)
    return m.group(1) if m else rendu


def mdc(texte):
    """Markdown d'une rubrique ; appels de note [^n] rendus en exposant (notes sous la clause)."""
    return md(re.sub(r"\[\^([^\]]+)\]", r"<sup>\1</sup>", texte))


def sortie(lang):
    """Chemin par défaut du PDF d'une langue : nom fixe lu dans data/i18n/<lang>.yml (pdf.fichier)."""
    return ROOT / "dist/pdf" / clausier.load_yaml(f"i18n/{lang}.yml")["pdf"]["fichier"]


class Document:
    def __init__(self, lang="en"):
        self.lang = lang
        self.i18n = clausier.load_yaml(f"i18n/{self.lang}.yml")
        self.p = self.i18n["pdf"]
        self.meta = clausier.load_yaml("metadata.yml", self.lang)
        self.segs = clausier.load_yaml("segments.yml", self.lang)
        self.clauses = clausier.published(clausier.load_clauses(lang=self.lang))
        self.champ_de = {r["titre"]: r["champ"] for lg in ("fr", self.lang)
                         for r in clausier.load_yaml("colonnes.yml", lg)["rubriques"]}
        self.noms = clausier.load_yaml("colonnes.yml", self.lang)["champs"]
        self.toc = []       # (ancre, titre)
        self.rendues = []   # identifiants des clauses placées dans les chapitres

    # ------------------------------------------------------------ outils
    @staticmethod
    def bloc(etat, contenu, balise="div", attrs=""):
        lang = ' lang="fr"' if etat == "non_traduite" else ""
        return f"<{balise}{attrs}{lang}>{contenu}</{balise}>"

    def chapitre(self, ancre, titre, corps, classe="", etat="traduite"):
        self.toc.append((ancre, titre))
        note = (f'<p class="repli">{self.p["francais_seulement"]}</p>' if etat == "non_traduite" else "")
        return (f'<section class="chapitre-bloc" id="{ancre}">'
                f'<h1 class="chapitre{(" " + classe) if classe else ""}">{esc(titre)}</h1>'
                f'{note}{self.bloc(etat, corps)}</section>')

    def page_md(self, kind, name):
        _, body, etat = clausier.load_page_lang(kind, name, self.lang)
        return md(body), etat

    # ------------------------------------------------------------ parties
    def couverture(self):
        segments = "".join(f"<li>{s['numero']}. {esc(s['libelle'])}</li>" for s in self.segs["segments"])
        return f"""<section class="couverture">
<p class="editeurs">{self.p["editeurs"]}</p>
<h1 class="titre-doc">{esc(self.i18n["titre_site"])}</h1>
<p class="sous-titre">{esc(self.p["sous_titre"])}</p>
<ul class="segments-couv">{segments}</ul>
<p class="version">{esc(self.p["version"].format(version=self.meta["version"]))}</p>
<p class="licence-couv">{esc(self.meta["licence_contenu"]["court"])}</p>
</section>"""

    def credits(self):
        lic = self.meta["licence_contenu"]
        site = self.meta["liens"]["site"] or ""
        pdf_fr = f"{site}telechargements/{PDF_V2.name}"
        return f"""<section class="credits">
<h2>{esc(self.p["h_credits"])}</h2>{self.travaux()}
<p>{esc(self.p["traduction"].format(version=self.meta["version"]))}</p>
<p>{esc(self.p["licence"].format(licence_court=lic["court"]))} <a href="{lic["url"]}">{lic["url"]}</a></p>
<p class="citer">{esc(self.p["citer"].format(attribution=lic["attribution"]))}</p>
<p>{self.p["liens"].format(site=f'<a href="{site}{prefixe(self.lang)}">{site}{prefixe(self.lang)}</a>',
                           pdf=f'<a href="{pdf_fr}" hreflang="fr">{pdf_fr}</a>')}</p>
<p>{esc(self.p["contact"].format(contact=self.meta["contact"]["propositions"]))}</p>
</section>"""

    def travaux(self):
        """Bandeau « travaux en cours » (data/langues.yml) : en tête des crédits, page 2."""
        if not clausier.bandeau_travaux(self.lang):
            return ""
        c = self.meta["contact"]["propositions"]
        lien = f'<a href="mailto:{esc(c)}">{esc(c)}</a>'
        return f'\n<p class="travaux">{self.i18n["bandeau"]["travaux"].format(lien=lien)}</p>'

    def sommaire(self):
        items = "".join(f'<li><a href="#{a}">{esc(t)}</a></li>' for a, t in self.toc)
        return (f'<nav class="sommaire" aria-label="{esc(self.p["sommaire"])}">'
                f'<h2>{esc(self.p["sommaire"])}</h2><ol>{items}</ol></nav>')

    def table_clause(self, c):
        rub = {self.champ_de.get(t): (t, m) for t, m in c.rubriques}
        lignes, adapt = [], ""
        for t, m in c.rubriques:
            champ = self.champ_de.get(t)
            if champ in ("niveau_1", "niveau_2"):
                continue
            if champ == "note_adaptation":
                if c["relecture"] == "a_faire":   # relecture de l'adaptation nationale à faire
                    adapt = f'<p class="relecture">{esc(self.i18n["bandeau"]["relecture"])}</p>'
                adapt += (f'<aside class="adaptation"><p class="titre-note">{esc(t)}</p>'
                         f'{mdc(m)}</aside>')
                continue
            lignes.append(f'<tr><th scope="row">{esc(t)}</th><td>{mdc(m)}</td></tr>')
        niv = [rub[k] for k in ("niveau_1", "niveau_2") if k in rub]
        niveaux = ""
        if niv:   # Must have et Nice to have côte à côte, comme dans le V2
            heads = "".join(f'<th scope="col">{esc(t)}</th>' for t, _ in niv)
            cells = "".join(f"<td>{mdc(m)}</td>" for _, m in niv)
            legende = f'<caption class="discrete">{c.id} : {esc(" / ".join(t for t, _ in niv))}</caption>'
            niveaux = self.bloc(c.etat, f"{legende}<thead><tr>{heads}</tr></thead><tbody><tr>{cells}</tr></tbody>",
                                "table", f' class="niveaux n{len(niv)}"')
        notes = ""
        if c.notes:
            notes = self.bloc(c.etat, "".join(f'<li id="n-{c.id}-{esc(n)}">[{esc(n)}] {sans_p(md(t))}</li>'
                                              for n, t in c.notes.items()), "ol", ' class="notes"')
        titre = self.bloc(c.etat, esc(c["titre"]), "span", ' class="titre-clause"')
        corps = self.bloc(c.etat, "".join(lignes), "tbody")
        self.rendues.append(c.id)
        return (f'<article class="clause" id="{c.id}"><table class="clause">'
                f'<caption><span class="ident">{c.id}</span> {titre}</caption>{corps}</table>'
                f'{niveaux}{adapt}{notes}</article>')

    def segment(self, s):
        _, body, etat = clausier.load_page_lang("segments", s["slug"], self.lang)
        body = re.sub(r'\[([^\]]+)\]\(#_bookmark0\)', r"\1", body)
        parts = re.split(r'(<!-- clauses section="[^"]+" -->)', body)
        rendu = []
        for p in parts:
            m = re.match(r'<!-- clauses section="(.+)" -->', p)
            if m:
                rendu.append("".join(self.table_clause(c) for c in self.clauses if c["section"] == m.group(1)))
            elif p.strip():
                rendu.append(self.bloc(etat, md(p)))
        titre = f"{s['numero']}. {s['libelle']}"
        self.toc.append((f"seg-{s['slug']}", titre))
        return (f'<section class="chapitre-bloc segment-bloc" id="seg-{s["slug"]}">'
                f'<h1 class="chapitre segment">{esc(titre)}</h1>{"".join(rendu)}</section>')

    def lexique(self):
        lex = clausier.load_yaml("lexique.yml", self.lang)
        etat = clausier.etat_yaml("lexique.yml", self.lang)
        cats = list(dict.fromkeys(t["categorie"] for t in lex["termes"]))
        out = [f"<p>{esc(lex['introduction'])}</p>"]
        for cat in cats:
            items = "".join(f"<dt>{esc(t['terme'] or '')}</dt><dd>{sans_p(md(t['definition']))}</dd>"
                            for t in lex["termes"] if t["categorie"] == cat)
            out.append(f"<h2>{esc(cat)}</h2><dl>{items}</dl>")
        return self.chapitre("lexique", self.p["lexique"], "".join(out), etat=etat)

    def html(self):
        """Document HTML complet, prêt pour WeasyPrint."""
        corps = []
        for ancre, cle, name in (("enjeux", "enjeux", "enjeux-et-objectifs"), ("approche", "approche", "approche"),
                                 ("comment-lire", "comment_lire", "comment-lire")):
            rendu, etat = self.page_md("pages", name)
            corps.append(self.chapitre(ancre, self.p[cle], rendu, "intro", etat))
        corps += [self.segment(s) for s in self.segs["segments"]]
        # chaque clause publiée une fois et une seule (un marqueur de section perdu ou répété
        # dans une introduction de segment traduite ne doit pas passer inaperçu)
        attendu, vu = Counter(c.id for c in self.clauses), Counter(self.rendues)
        if vu != attendu:
            ecarts = sorted((attendu - vu).keys()) + sorted((vu - attendu).keys())
            raise ValueError("clauses absentes ou en double dans le PDF (marqueur "
                             f"<!-- clauses section --> d'une introduction de segment) : {', '.join(ecarts)}")
        corps.append(self.lexique())
        rendu, etat = self.page_md("pages", "sources-documentaires")
        corps.append(self.chapitre("sources", self.p["sources"], rendu, etat=etat))
        rendu, etat = self.page_md("pages", "remerciements")
        corps.append(self.chapitre("remerciements", self.p["remerciements"], rendu, etat=etat))
        gabarit = (PRINT / "gabarit.html").read_text(encoding="utf-8")
        return gabarit.format_map({
            "lang": self.lang, "titre": esc(self.i18n["titre_site"]),
            "description": esc(self.i18n["description"]),
            "auteurs": "French Tech Corporate Community (FTCC); Institut du Numérique Responsable (INR)",
            "titre_court": esc(f'{self.i18n["titre_site"]} V{self.meta["version"]}'),
            "couverture": self.couverture(), "credits": self.credits(), "sommaire": self.sommaire(),
            "corps": "\n".join(corps),
        })


def document(lang="en", force=False):
    """HTML du PDF (tests et contrôle)."""
    if not force:
        build_excel.exiger_traduction(lang)
    return Document(lang).html()


def build(out=None, force=False, lang="en"):
    """Écrit le PDF d'une langue traduite ; renvoie son chemin. Lève
    build_excel.TraductionIncomplete si la traduction est incomplète, sauf force."""
    from weasyprint import HTML
    out = Path(out) if out else sortie(lang)
    texte = document(lang, force)
    out.parent.mkdir(parents=True, exist_ok=True)
    HTML(string=texte, base_url=str(PRINT) + "/").write_pdf(
        out, pdf_variant="pdf/ua-1", uncompressed_pdf=False, custom_metadata=True)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--lang", default="en", choices=clausier.LANGUES[1:])
    ap.add_argument("--out", default=None)
    ap.add_argument("--force", action="store_true", help="traduction incomplète : générer quand même (essai)")
    a = ap.parse_args(argv)
    try:
        out = build(a.out, a.force, a.lang)
    except build_excel.TraductionIncomplete as e:
        sys.exit(str(e))
    print(f"PDF -> {out.relative_to(ROOT) if out.is_relative_to(ROOT) else out}")


if __name__ == "__main__":
    main()

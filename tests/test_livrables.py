# -*- coding: utf-8 -*-
"""Tests des livrables : classeur Excel, site, cohérence des identifiants entre formats."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlparse

import openpyxl

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import build_excel  # noqa: E402
import build_site  # noqa: E402
import clausier  # noqa: E402

TMP = Path(tempfile.mkdtemp(prefix="clausier-tests-"))
CLAUSES = clausier.published(clausier.load_clauses())
IDS = [c.id for c in CLAUSES]

# budgets de poids (octets) : un dépassement doit être justifié
BUDGET = {"html": 60_000, "css": 15_000, "js": 15_000, "json": 200_000}


def setUpModule():
    build_excel.build(TMP / "clausier.xlsx", preselect=["COM-Q-13", "MAT-Q-02", "IA-Q-06"])
    build_site.EXCEL = TMP / "clausier.xlsx"
    build_site.build_all(TMP / "site")


def tearDownModule():
    shutil.rmtree(TMP, ignore_errors=True)


class TestExcel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.wb = openpyxl.load_workbook(TMP / "clausier.xlsx")

    def test_feuilles(self):
        self.assertEqual(self.wb.sheetnames, ["Présentation", "Catalogue", "Sélection",
                                              "Clauses retenues", "Lexique", "Références", "Crédits",
                                              "Données"])
        self.assertEqual(self.wb["Données"].sheet_state, "hidden")

    def test_catalogue_complet_et_fidele(self):
        ws = self.wb["Catalogue"]
        head = [c.value for c in ws[1]]
        self.assertEqual([ws.cell(r, 1).value for r in range(2, ws.max_row + 1)], IDS)
        champ = {r["titre"]: r["champ"] for r in clausier.load_yaml("colonnes.yml")["rubriques"]}
        col = {k: head.index(h) + 1 for k, h in [("commentaire", "Commentaire"), ("exigences", "Exigences"),
               ("livrables", "Livrables"), ("questions", "Questions"),
               ("niveau_1", "Niveau 1 (Must have)"), ("niveau_2", "Niveau 2 (Nice to have)")]}
        for r, c in enumerate(CLAUSES, start=2):
            self.assertEqual(ws.cell(r, 2).value, c["titre"])
            for titre, md in c.rubriques:
                self.assertEqual(ws.cell(r, col[champ[titre]]).value, clausier.md_to_plain(md, c.notes),
                                 f"{c.id} {titre}")
        self.assertIn("Catalogue", ws.tables)

    def test_selection_liste_deroulante_et_formules(self):
        ws = self.wb["Sélection"]
        dvs = ws.data_validations.dataValidation
        self.assertEqual(len(dvs), 1)
        self.assertEqual(dvs[0].formula1, '"Oui,Non"')
        self.assertEqual(str(dvs[0].sqref), f"F4:F{len(IDS) + 3}")
        self.assertTrue(str(ws["G4"].value).startswith("=IF(F4=\"Oui\""))
        ret = self.wb["Clauses retenues"]
        self.assertIn("MATCH(1,", ret["B3"].value)
        for row in ret.iter_rows(min_row=3):
            for cell in row:
                v = str(cell.value or "")
                self.assertNotRegex(v, r"\b(FILTER|XLOOKUP|SORT|UNIQUE|SEQUENCE)\(")

    def test_credits_paul_saulnier(self):
        textes = " ".join(str(c.value) for row in self.wb["Crédits"].iter_rows() for c in row if c.value)
        self.assertIn("Paul Saulnier — Contribution initiale à la structuration et à la préparation "
                      "du classeur Excel du Clausier Numérique Responsable V2", textes)
        self.assertIn("CC BY 4.0", textes)
        self.assertIn(clausier.load_yaml("metadata.yml")["licence_contenu"]["attribution"], textes)

    def test_reproductible(self):
        autre = TMP / "bis.xlsx"
        build_excel.build(autre, preselect=["COM-Q-13", "MAT-Q-02", "IA-Q-06"])
        self.assertEqual(autre.read_bytes(), (TMP / "clausier.xlsx").read_bytes())

    def test_valeurs_identiques_a_la_reference(self):
        """Toutes les cellules du classeur français, feuille par feuille, face à une empreinte.

        Un changement voulu se constate ici : CLAUSIER_MAJ_REFERENCE=1 puis relire le diff."""
        import hashlib
        ref = ROOT / "tests/donnees/reference-fr-excel.json"
        emp = {ws.title: hashlib.sha256(json.dumps([[c.value for c in row] for row in ws.iter_rows()],
                                                   ensure_ascii=False, default=str).encode()).hexdigest()
               for ws in self.wb}
        if os.environ.get("CLAUSIER_MAJ_REFERENCE") == "1":
            ref.write_text(json.dumps(emp, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        self.assertEqual(emp, json.loads(ref.read_text(encoding="utf-8")))

    @unittest.skipUnless(shutil.which("soffice"), "LibreOffice absent")
    def test_recalcul_libreoffice(self):
        """Les clauses pré-cochées remontent dans « Clauses retenues », sans erreur."""
        out = TMP / "lo"
        subprocess.run(["soffice", "--headless", "--convert-to", "xlsx", "--outdir", str(out),
                        str(TMP / "clausier.xlsx")], check=True, capture_output=True, timeout=180)
        wb = openpyxl.load_workbook(out / "clausier.xlsx", data_only=True)
        self.assertEqual(wb["Sélection"]["C2"].value, 3)
        ret = wb["Clauses retenues"]
        self.assertEqual([ret.cell(r, 2).value for r in range(3, 6)], ["COM-Q-13", "MAT-Q-02", "IA-Q-06"])
        self.assertIn(ret.cell(6, 2).value, (None, ""))
        self.assertEqual(ret["C5"].value, "Sobriété du Modèle")
        # les listes gardent leurs sauts de ligne (H = Niveau 1)
        self.assertIn("\n• ", ret["H3"].value)
        erreurs = [c.coordinate for ws in wb for row in ws.iter_rows() for c in row
                   if isinstance(c.value, str) and c.value.startswith("#")]
        self.assertEqual(erreurs, [])


class TestAllerRetourExcel(unittest.TestCase):
    @unittest.skipUnless(shutil.which("soffice"), "LibreOffice absent")
    def test_toutes_les_clauses_retenues_sans_perte(self):
        """102 clauses retenues : chaque cellule recalculée égale le texte Markdown."""
        src = TMP / "tout.xlsx"
        build_excel.build(src, preselect=IDS)
        out = TMP / "tout-lo"
        subprocess.run(["soffice", "--headless", "--convert-to", "xlsx", "--outdir", str(out), str(src)],
                       check=True, capture_output=True, timeout=180)
        wb = openpyxl.load_workbook(out / "tout.xlsx", data_only=True)
        ret = wb["Clauses retenues"]
        head = [c.value for c in ret[2]]
        champ = {r["titre"]: r["champ"] for r in clausier.load_yaml("colonnes.yml")["rubriques"]}
        noms = clausier.load_yaml("colonnes.yml")["champs"]
        for i, c in enumerate(CLAUSES, start=3):
            self.assertEqual(ret.cell(i, 2).value, c.id)
            self.assertEqual(ret.cell(i, 3).value, c["titre"])
            attendu = {k: "" for k in noms}
            for titre, md in c.rubriques:
                attendu[champ[titre]] = clausier.md_to_plain(md, c.notes)
            for k, h in noms.items():
                self.assertEqual(ret.cell(i, head.index(h) + 1).value or "", attendu[k], f"{c.id} {h}")
        erreurs = [c.coordinate for ws in wb for row in ws.iter_rows() for c in row
                   if isinstance(c.value, str) and c.value.startswith("#")]
        self.assertEqual(erreurs, [])


class Liens(HTMLParser):
    def __init__(self):
        super().__init__()
        self.refs, self.h1, self.lang, self.ext, self.buttons = [], 0, None, [], []
        self._btn = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "html":
            self.lang = a.get("lang")
        if tag == "h1":
            self.h1 += 1
        for k in ("href", "src"):
            if a.get(k):
                self.refs.append(a[k])
        chargee = tag == "script" or (tag == "link" and a.get("rel") in ("stylesheet", "preload", "icon"))
        if chargee and (a.get("src") or a.get("href") or "").startswith("http"):
            self.ext.append(a.get("src") or a.get("href"))
        if tag == "button":
            self._btn = ""

    def handle_data(self, data):
        if self._btn is not None:
            self._btn += data

    def handle_endtag(self, tag):
        if tag == "button" and self._btn is not None:
            self.buttons.append(self._btn.strip())
            self._btn = None


class TestSite(unittest.TestCase):
    site = TMP / "site"

    def pages(self):
        """Pages françaises (les sites en/ et nl/ ont leurs tests : test_site_en.py, test_livrables_nl.py)."""
        return sorted(p for p in self.site.rglob("*.html")
                      if not p.relative_to(self.site).as_posix().startswith(("en/", "nl/")))

    def test_classeur_reserve_aux_adherents(self):
        """Le site ne publie pas le classeur Excel : il renvoie vers l'espace membre."""
        self.assertEqual([*self.site.rglob("*.xlsx"), *self.site.rglob("*.docx")], [])
        for f in list(self.site.rglob("*.html")) + list(self.site.rglob("*.txt")):
            self.assertNotIn(".xlsx", f.read_text(encoding="utf-8"), f)
        accueil = (self.site / "index.html").read_text(encoding="utf-8")
        self.assertIn("members.isit-europe.org", accueil)

    def test_une_page_par_clause(self):
        for cid in IDS:
            self.assertTrue((self.site / f"clausier/clauses/{cid}/index.html").exists(), cid)

    def test_liens_internes_et_ressources(self):
        cassés = []
        for p in self.pages():
            parser = Liens()
            parser.feed(p.read_text(encoding="utf-8"))
            for ref in parser.refs:
                u = urlparse(ref)
                if u.scheme or ref.startswith(("#", "mailto:")):
                    continue
                base = self.site if u.path.startswith("/") else p.parent
                cible = (base / unquote(u.path).lstrip("/")).resolve()
                if cible.is_dir():
                    cible = cible / "index.html"
                if not cible.exists():
                    cassés.append(f"{p.relative_to(self.site)} -> {ref}")
        self.assertEqual(cassés, [])

    def test_accessibilite_de_base(self):
        for p in self.pages():
            parser = Liens()
            parser.feed(p.read_text(encoding="utf-8"))
            rel = p.relative_to(self.site)
            self.assertEqual(parser.lang, "fr", rel)
            self.assertEqual(parser.h1, 1, rel)
            self.assertTrue(all(parser.buttons), f"{rel} : bouton sans texte")

    def test_aucune_ressource_externe(self):
        for p in self.pages():
            parser = Liens()
            parser.feed(p.read_text(encoding="utf-8"))
            self.assertEqual(parser.ext, [], p)

    def test_compatible_csp_sans_inline(self):
        """L'hébergeur applique script-src 'self' et style-src 'self' : rien d'inline."""
        for p in self.pages():
            h = p.read_text(encoding="utf-8")
            self.assertNotRegex(h, r"<script(?![^>]*\b(src=|type=\"application/ld\+json\"))[^>]*>", p)
            self.assertNotIn("<style", h, p)
            self.assertNotRegex(h, r"\sstyle=\"", p)
            self.assertNotRegex(h, r"\son[a-z]+=\"", p)
        self.assertTrue((self.site / ".htaccess").exists())

    def test_referencement_et_ia(self):
        for f in ("robots.txt", "llms.txt", "llms-full.txt"):
            self.assertTrue((self.site / f).exists(), f)
        cle = clausier.load_yaml("metadata.yml").get("indexnow_cle")
        if cle:
            self.assertEqual((self.site / f"{cle}.txt").read_text(encoding="utf-8"), cle)
        full = (self.site / "llms-full.txt").read_text(encoding="utf-8")
        for c in CLAUSES:
            self.assertIn(f"### {c.id} — {c['titre']}", full)
            for _, md in c.rubriques:
                self.assertIn(md, full, c.id)
        page = (self.site / "clausier/clauses/CLD-Q-01/index.html").read_text(encoding="utf-8")
        ld = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', page).group(1))
        self.assertEqual(ld["identifier"], "CLD-Q-01")
        self.assertEqual(ld["license"], "https://creativecommons.org/licenses/by/4.0/")
        if clausier.load_yaml("metadata.yml")["liens"]["site"]:
            self.assertIn('rel="canonical"', page)
            self.assertTrue((self.site / "sitemap.xml").exists())

    def test_mesure_audience_conditionnelle(self):
        site = build_site.Site(TMP / "site-m")
        site.meta["matomo"] = {"url": "https://analytic.institutnr.org:8443/", "site_id": 99}
        balise = site.balise_mesure("../")
        self.assertIn('data-site="99"', balise)
        self.assertIn("assets/mesure.js", balise)
        site.meta["matomo"]["site_id"] = None
        self.assertEqual(site.balise_mesure("../"), "")
        htaccess = (ROOT / "site/htaccess").read_text(encoding="utf-8")
        self.assertIn("script-src 'self' https://analytic.institutnr.org:8443", htaccess)

    def test_pages_html_revalidees_a_chaque_visite(self):
        """Les pages HTML ne portent pas de version : un cache d'une heure montrait l'ancien
        menu après un déploiement. Le navigateur revalide chaque page (304 si inchangée)."""
        htaccess = (ROOT / "site/htaccess").read_text(encoding="utf-8")
        self.assertIn('ExpiresByType text/html "access plus 0 seconds"', htaccess)
        self.assertNotIn('ExpiresByType text/html "access plus 1 hour"', htaccess)

    def test_pages_legales(self):
        pied = (self.site / "index.html").read_text(encoding="utf-8")
        for page in ("mentions-legales", "accessibilite", "cookies"):
            self.assertTrue((self.site / page / "index.html").exists(), page)
            self.assertIn(f'href="{page}/"', pied)
        self.assertNotIn("à compléter", (self.site / "mentions-legales/index.html").read_text(encoding="utf-8"))

    def test_budgets_de_poids(self):
        for p in self.site.rglob("*"):
            ext = p.suffix.lstrip(".")
            if p.is_file() and ext in BUDGET:
                self.assertLessEqual(p.stat().st_size, BUDGET[ext], f"{p.name} dépasse {BUDGET[ext]} octets")

    def test_donnees_json_coherentes(self):
        d = json.loads((self.site / "donnees/clauses.json").read_text(encoding="utf-8"))
        self.assertEqual([c["id"] for c in d["clauses"]], IDS)
        par_id = {c.id: c for c in CLAUSES}
        for c in d["clauses"]:
            self.assertEqual(c["rubriques"], [list(r) for r in par_id[c["id"]].rubriques])

    def test_meme_identifiant_meme_clause(self):
        """Markdown, site et Excel désignent la même clause par le même identifiant."""
        ws = openpyxl.load_workbook(TMP / "clausier.xlsx")["Catalogue"]
        excel = {ws.cell(r, 1).value: ws.cell(r, 2).value for r in range(2, ws.max_row + 1)}
        for c in CLAUSES:
            page = (self.site / f"clausier/clauses/{c.id}/index.html").read_text(encoding="utf-8")
            h1 = re.search(r"<h1>(.*?)</h1>", page).group(1)
            self.assertEqual(build_site.html.unescape(h1), c["titre"])
            self.assertEqual(excel[c.id], c["titre"])

    def test_credits_site(self):
        page = (self.site / "credits/index.html").read_text(encoding="utf-8")
        self.assertIn("<b>Damien Vouzellaud</b> (Groupe EDF)", page)
        self.assertIn('id="reutiliser"', page)
        self.assertIn("Institut du Numérique Responsable (INR) et French Tech Corporate Community", page)
        self.assertIn("<b>Paul Saulnier</b> — Contribution initiale à la structuration et à la "
                      "préparation du classeur\nExcel du Clausier Numérique Responsable V2", page)




def texte_des_clauses(site):
    """{ID: texte des rubriques, niveaux et notes de la fiche}, balises retirées."""
    import html as _html
    out = {}
    for page in sorted((site / "clausier/clauses").glob("*/index.html")):
        h = page.read_text(encoding="utf-8")
        blocs = re.findall(r'<section class="(?:rubrique|niveau [^"]*) contenu">(.*?)</section>', h, re.S)
        blocs += re.findall(r'<div class="footnotes">(.*?)</div>', h, re.S)
        texte = _html.unescape(re.sub(r"<[^>]+>", " ", " ".join(blocs)))
        out[page.parent.name] = re.sub(r"\s+", " ", texte).strip()
    return out


class TestNonRegressionFrancais(unittest.TestCase):
    """Le site français peut évoluer (mise en page, libellés), pas le texte des clauses."""
    REF = ROOT / "tests/donnees/reference-fr-clauses.json"

    def test_texte_des_clauses_identique_a_la_reference(self):
        ref = json.loads(self.REF.read_text(encoding="utf-8"))
        self.assertEqual(texte_des_clauses(TMP / "site"), ref)

    PAGES = {"index.html": "index.html", "clausier/index.html": "catalogue.html",
             "clausier/clauses/COM-E-01/index.html": "fiche-COM-E-01.html",
             "selection/index.html": "selection.html", "404.html": "404.html", "llms.txt": "llms.txt"}
    DOSSIER = ROOT / "tests/donnees/reference-fr-pages"

    def test_pages_de_reference_identiques(self):
        """Pages entières du site français, empreinte des ressources et dates neutralisées.

        Un changement voulu du site français se constate ici : régénérer la référence avec
        CLAUSIER_MAJ_REFERENCE=1 python -m unittest tests.test_livrables, puis relire le diff."""
        maj = os.environ.get("CLAUSIER_MAJ_REFERENCE") == "1"
        for src, nom in self.PAGES.items():
            texte = re.sub(r"\?v=[0-9a-f]{10}", "?v=X", (TMP / "site" / src).read_text(encoding="utf-8"))
            # dates de mise à jour : elles suivent l'historique Git, pas le rendu
            texte = re.sub(r'<time datetime="[^"]*">[^<]*</time>', "<time>DATE</time>", texte)
            texte = re.sub(r'"dateModified":"[^"]*"', '"dateModified":"DATE"', texte)
            ref = self.DOSSIER / nom
            if maj:
                ref.parent.mkdir(parents=True, exist_ok=True)
                ref.write_text(texte, encoding="utf-8")
            self.assertEqual(texte, ref.read_text(encoding="utf-8"), src)

    def test_404_liens_absolus(self):
        """La 404 est servie à n'importe quelle profondeur : ses liens internes sont absolus."""
        parser = Liens()
        parser.feed((TMP / "site/404.html").read_text(encoding="utf-8"))
        relatifs = [r for r in parser.refs
                    if not urlparse(r).scheme and not r.startswith(("/", "#", "mailto:"))]
        self.assertEqual(relatifs, [])


class TestJavascript(unittest.TestCase):
    @unittest.skipUnless(shutil.which("node"), "node absent")
    def test_libelles_sans_i18n_js_pas_de_undefined(self):
        """Si assets/i18n.js ne charge pas, clausier.js n'affiche jamais « undefined »."""
        script = r"""
const fs=require("fs"),vm=require("vm");
const etat={textContent:"init"};
const btn={dataset:{id:"COM-E-01"},setAttribute(){},closest(){return null},addEventListener(){},querySelector(){return etat}};
const ctx={window:{},localStorage:{getItem(){return '["COM-E-01"]'},setItem(){}},
  document:{documentElement:{lang:"fr"},querySelectorAll(q){return q.startsWith("button.retenir")?[btn]:[]},
  getElementById(){return null},querySelector(){return null},addEventListener(e,f){f()}},
  location:{search:"",pathname:"/"},history:{replaceState(){}},URLSearchParams,fetch:()=>Promise.reject()};
vm.createContext(ctx); vm.runInContext(fs.readFileSync(process.argv[1],"utf8"),ctx);
process.stdout.write(String(etat.textContent));
"""
        out = subprocess.run(["node", "-e", script, str(ROOT / "site/assets/clausier.js")],
                             capture_output=True, text=True, check=True).stdout
        self.assertNotIn("undefined", out)
        self.assertEqual(out, "init")   # le libellé produit par le serveur reste affiché


if __name__ == "__main__":
    unittest.main()

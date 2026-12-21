# -*- coding: utf-8 -*-
"""Tests du site anglais (/en/) : pages, bascule de langue, hreflang, états de traduction.

Le site est construit dans un bac à sable où quatre clauses communes ont un état connu :
COM-E-01 traduite, COM-E-02 périmée, COM-E-03 traduite avec note d'adaptation,
COM-E-04 non traduite (repli sur le français).
"""
import json
import re
import shutil
import string
import sys
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlparse

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(Path(__file__).parent))
import build_site  # noqa: E402
import clausier  # noqa: E402
from test_traduction import BacASable  # noqa: E402

TMP = Path(tempfile.mkdtemp(prefix="clausier-site-en-"))
SITE = TMP / "site"
BASE = clausier.load_yaml("metadata.yml")["liens"]["site"]
BAC = BacASable()


def setUpModule():
    BAC.__enter__()
    # site à deux langues : le néerlandais publié a ses propres tests (test_livrables_nl.py)
    langues = clausier.DATA / "langues.yml"
    langues.write_text(re.sub(r"(?m)^site:.*$", "site: [fr, en]", langues.read_text(encoding="utf-8")),
                       encoding="utf-8")
    BAC.ecrire_en("COM-E-01", titre="The CONTRACTOR must have a CSR approach")
    BAC.ecrire_en("COM-E-02", titre="An outdated translation", empreinte_ok=False)
    dest = BAC.ecrire_en("COM-E-03", titre="An adapted clause", entete_sup="adaptation: true\n")
    dest.write_text(dest.read_text(encoding="utf-8")
                    + "## Adaptation note\n\nThe French RGAA is replaced by EN 301 549.\n", encoding="utf-8")
    build_site.build_all(SITE)


def tearDownModule():
    BAC.__exit__(None, None, None)
    shutil.rmtree(TMP, ignore_errors=True)


class Page(HTMLParser):
    """Liens et attributs utiles d'une page."""

    def __init__(self, path):
        super().__init__()
        self.path = path
        self.lang = None
        self.liens = []        # (balise, attributs) des <a> et <link>
        self.refs = []         # toutes les adresses href/src
        self.feed(path.read_text(encoding="utf-8"))

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "html":
            self.lang = a.get("lang")
        if tag in ("a", "link"):
            self.liens.append((tag, a))
        for k in ("href", "src"):
            if a.get(k):
                self.refs.append(a[k])

    def cible(self, ref):
        """Fichier visé par une adresse interne (None pour une adresse externe)."""
        u = urlparse(ref)
        if ref.startswith(BASE or "\0"):
            return (SITE / unquote(ref[len(BASE):]).split("?")[0].split("#")[0] / "index.html").resolve()
        if u.scheme or ref.startswith(("#", "mailto:")):
            return None
        base = SITE if u.path.startswith("/") else self.path.parent
        p = (base / unquote(u.path).lstrip("/")).resolve()
        return p / "index.html" if p.is_dir() or not p.suffix else p

    def alternates(self):
        return {a["hreflang"]: self.cible(a["href"]) for t, a in self.liens
                if t == "link" and a.get("rel") == "alternate" and a.get("hreflang")}

    def bascule(self):
        return [a for t, a in self.liens if t == "a" and "bascule" in (a.get("class") or "")]


def pages_html(racine, sans_en=False):
    out = {p.relative_to(racine).as_posix() for p in racine.rglob("*.html")}
    return {p for p in out if not p.startswith("en/")} if sans_en else out


def equivalent(path):
    """Page de l'autre langue pour un fichier du site."""
    rel = path.resolve().relative_to(SITE.resolve()).as_posix()
    return (SITE / (rel[3:] if rel.startswith("en/") else "en/" + rel)).resolve()


def lire(rel):
    return (SITE / rel).read_text(encoding="utf-8")


class TestPagesEn(unittest.TestCase):
    def test_memes_pages_dans_les_deux_langues(self):
        self.assertEqual(pages_html(SITE / "en"), pages_html(SITE, sans_en=True))

    def test_html_lang_en(self):
        for p in (SITE / "en").rglob("*.html"):
            self.assertEqual(Page(p).lang, "en", p)

    def test_og_locale(self):
        self.assertIn('<meta property="og:locale" content="en_GB">', lire("en/index.html"))
        self.assertIn('<meta property="og:locale" content="fr_FR">', lire("index.html"))

    def test_hreflang_reciproques(self):
        """Réciproques entre pages indexables ; aucun hreflang si l'une des deux est en repli (noindex)."""
        avec = 0
        for p in SITE.rglob("index.html"):
            alt = Page(p).alternates()
            if "noindex" in p.read_text(encoding="utf-8") or "noindex" in equivalent(p).read_text(encoding="utf-8"):
                self.assertEqual(alt, {}, p)
                continue
            avec += 1
            self.assertEqual(set(alt), {"fr", "en", "x-default"}, p)
            fr, en = (p.resolve(), equivalent(p)) if "/en/" not in p.as_posix() else (equivalent(p), p.resolve())
            self.assertEqual((alt["fr"], alt["en"], alt["x-default"]), (fr, en, fr), p)
        self.assertGreater(avec, 10)

    def test_bascule_de_langue_vers_page_equivalente(self):
        for p in SITE.rglob("*.html"):
            b = Page(p).bascule()
            self.assertEqual(len(b), 1, p)
            vers = Page(p).cible(b[0]["href"])
            if p.name == "404.html":
                self.assertTrue(vers.exists(), p)
            else:
                self.assertEqual(vers, equivalent(p), p)
            self.assertEqual(b[0]["hreflang"], "fr" if "/en/" in p.as_posix() else "en", p)

    def test_liens_en_restent_en_anglais(self):
        """Tout lien interne d'une page anglaise vise /en/, sauf les renvois explicites (hreflang="fr")
        et les ressources partagées."""
        racine = SITE.resolve()
        partages = ("assets/", "telechargements/")
        for p in (SITE / "en").rglob("*.html"):
            page = Page(p)
            for t, a in page.liens:
                if t != "a" or a.get("hreflang") == "fr" or not a.get("href"):
                    continue
                c = page.cible(a["href"])
                if c is None:
                    continue
                rel = c.relative_to(racine).as_posix()
                self.assertTrue(rel.startswith(("en/",) + partages), f"{p.relative_to(SITE)} -> {a['href']}")

    def test_aucun_lien_casse_en(self):
        casses = []
        for p in (SITE / "en").rglob("*.html"):
            page = Page(p)
            for ref in page.refs:
                c = page.cible(ref)
                if c is not None and not c.exists():
                    casses.append(f"{p.relative_to(SITE)} -> {ref}")
        self.assertEqual(casses, [])

    def test_bandeau_traduction_et_lien_fr(self):
        for p in (SITE / "en").rglob("*.html"):
            h = p.read_text(encoding="utf-8")
            self.assertIn("English translation and international adaptation of version 2.2. "
                          "The French version prevails.", h, p)
        page = Page(SITE / "en/clausier/clauses/COM-E-01/index.html")
        fr = [a for t, a in page.liens if t == "a" and a.get("hreflang") == "fr" and "bascule" not in a.get("class", "")]
        self.assertEqual([c for c in (page.cible(a["href"]) for a in fr) if c is not None],
                         [(SITE / "clausier/clauses/COM-E-01/index.html").resolve()])
        self.assertNotIn("English translation and international adaptation", lire("index.html"))

    def test_404_en(self):
        page = Page(SITE / "en/404.html")
        internes = [r for r in page.refs if not urlparse(r).scheme and not r.startswith(("#", "mailto:"))]
        self.assertTrue(all(r.startswith("/") for r in internes), internes)
        self.assertIn('href="/en/clausier/"', lire("en/404.html"))
        self.assertIn("ErrorDocument 404 /en/404.html", lire("en/.htaccess"))

    def test_accueil_en(self):
        h = lire("en/index.html")
        self.assertIn(clausier.load_yaml("metadata.yml")["liens"]["espace_membre_classeur"], h)
        self.assertRegex(h, r"\d (MB|kB)\b")
        self.assertNotRegex(h, r"\d (Mo|Ko)\b")


class TestEtatsDeTraduction(unittest.TestCase):
    def test_non_traduite_affichee_en_francais(self):
        h = lire("en/clausier/clauses/COM-E-04/index.html")
        self.assertIn("Not yet translated: French text shown.", h)
        self.assertRegex(h, r'<h1 lang="fr">')
        self.assertRegex(h, r'<div lang="fr">')

    def test_niveaux_reconnus_quelle_que_soit_la_langue(self):
        """Niveaux 1 et 2 mis en forme sur une fiche traduite comme sur une fiche en repli français."""
        for ident in ("COM-E-01", "COM-E-04"):
            h = lire(f"en/clausier/clauses/{ident}/index.html")
            self.assertIn('class="niveau n1 contenu"', h, ident)

    def test_perimee_affiche_bandeau(self):
        h = lire("en/clausier/clauses/COM-E-02/index.html")
        self.assertIn("Translation being updated. The French version prevails.", h)
        self.assertNotIn('<h1 lang="fr">', h)
        self.assertNotIn('<div lang="fr">', h)

    def test_traduite_sans_bandeau_d_etat(self):
        h = lire("en/clausier/clauses/COM-E-01/index.html")
        self.assertIn("<h1>The CONTRACTOR must have a CSR approach</h1>", h)
        self.assertNotIn("Not yet translated", h)
        self.assertNotIn("Translation being updated", h)

    def test_adaptation_note_distincte(self):
        h = lire("en/clausier/clauses/COM-E-03/index.html")
        m = re.search(r'<aside class="adaptation[^"]*"[^>]*>(.*?)</aside>', h, re.S)
        self.assertIsNotNone(m)
        self.assertIn("Adaptation note", m.group(1))
        self.assertIn("EN 301 549", m.group(1))
        self.assertNotIn("<h2>Adaptation note</h2>", h.replace(m.group(0), ""))

    def test_catalogue_marque_les_etats(self):
        h = lire("en/clausier/index.html")
        def ligne(ident):
            return re.search(rf'<li class="([^"]*)" data-id="{ident}"', h).group(1).split()
        self.assertIn("non-traduite", ligne("COM-E-04"))
        self.assertIn("perimee", ligne("COM-E-02"))
        self.assertEqual(ligne("COM-E-01"), ["ligne"])
        self.assertIn("Not yet translated", h)
        self.assertEqual(re.findall(r'<li class="([^"]*)" data-id="COM-E-04"', lire("clausier/index.html")), ["ligne"])

    def test_clauses_json_en(self):
        d = json.loads(lire("en/donnees/clauses.json"))
        etats = {c["id"]: c["etat"] for c in d["clauses"]}
        self.assertEqual(len(etats), len(clausier.published(clausier.load_clauses())))
        self.assertEqual((etats["COM-E-01"], etats["COM-E-02"], etats["COM-E-04"]),
                         ("traduite", "perimee", "non_traduite"))


class TestPasDeDoublon(unittest.TestCase):
    """Une page anglaise en repli français n'est pas proposée aux moteurs (contenu dupliqué)."""

    def test_repli_noindex_sans_hreflang(self):
        en = lire("en/clausier/clauses/COM-E-04/index.html")
        self.assertIn('<meta name="robots" content="noindex">', en)
        self.assertNotIn('rel="alternate"', en)
        self.assertNotIn('hreflang="en" href=', lire("clausier/clauses/COM-E-04/index.html"))

    def test_traduite_indexable_avec_hreflang(self):
        en = lire("en/clausier/clauses/COM-E-01/index.html")
        self.assertNotIn("noindex", en)
        self.assertIn('rel="alternate" hreflang="en"', lire("clausier/clauses/COM-E-01/index.html"))

    @unittest.skipUnless(BASE, "URL du site inconnue")
    def test_sitemap_sans_repli(self):
        s = lire("sitemap.xml")
        self.assertNotIn(f"<loc>{BASE}en/clausier/clauses/COM-E-04/</loc>", s)
        self.assertIn(f"<loc>{BASE}clausier/clauses/COM-E-04/</loc>", s)

    def test_llms_full_en_sans_texte_francais(self):
        full = lire("en/llms-full.txt")
        bloc = full.split("### COM-E-04")[1].split("\n### ")[0]
        self.assertIn("Not yet translated", bloc)
        self.assertNotIn("####", bloc)
        self.assertNotIn("Garantie qu'aucune autorité", full)

    def test_titre_de_page_en_anglais(self):
        self.assertIn("— Sustainable IT Procurement Clause Book</title>", lire("en/clausier/index.html"))
        self.assertIn('og:site_name" content="Sustainable IT Procurement Clause Book"', lire("en/index.html"))

    def test_francais_sans_marque_de_repli(self):
        for p in pages_html(SITE, sans_en=True):
            h = lire(p)
            # hors <html> et la langue courante du sélecteur, aucun lang="fr" : pas de repli
            h_sans = h.replace('<html lang="fr">', "").replace('aria-current="true" lang="fr">', "")
            self.assertNotIn(' lang="fr">', h_sans, p)
            self.assertNotIn("bandeau-trad", h, p)
            self.assertNotIn("noindex", h, p)

    def test_chapo_en_repli_marque(self):
        for p in (SITE / "en/clausier/clauses").rglob("index.html"):
            h = p.read_text(encoding="utf-8")
            if '<p class="chapo"' in h and "Not yet translated" in h:
                self.assertIn('<p class="chapo" lang="fr">', h, p)


class TestJournal(unittest.TestCase):
    """Rubrique « Changes since V2 » des fiches anglaises."""

    def test_journal_francais_marque_sur_page_anglaise(self):
        # bac à sable : MAT-Q-04 n'a pas de traduction, son journal reste en français
        src = (SITE / "en/clausier/clauses/MAT-Q-04/index.html").read_text(encoding="utf-8")
        trace = re.search(r'<aside class="trace".*?</aside>', src, re.S).group(0)
        self.assertIn('<li lang="fr">2026-12-08 : Niveau 1', trace)

    def test_journal_non_traduit_marque_en_francais(self):
        fr = [{"date": "2026-12-08", "description": "Niveau 1 corrigé."}]
        self.assertIn('<li lang="fr">2026-12-08 : Niveau 1 corrigé.</li>', build_site.journal_html(fr, None, "en"))
        self.assertEqual(build_site.journal_html(fr, None, "fr"), "<li>2026-12-08 : Niveau 1 corrigé.</li>")
        en = [{"date": "2026-12-08", "description": "Level 1 corrected."}]
        self.assertEqual(build_site.journal_html(fr, en, "en"), "<li>2026-12-08: Level 1 corrected.</li>")


class TestCommun(unittest.TestCase):
    @unittest.skipUnless(BASE, "URL du site inconnue")
    def test_sitemap_deux_langues(self):
        s = lire("sitemap.xml")
        for url in ("", "clausier/", "en/", "en/clausier/clauses/COM-E-01/"):
            self.assertIn(f"<loc>{BASE}{url}</loc>", s)
        self.assertNotIn("selection/", s)

    def test_robots_et_llms_deux_langues(self):
        self.assertIn("/en/llms.txt", lire("robots.txt"))
        self.assertIn("en/llms-full.txt", lire("llms.txt"))
        self.assertIn("llms-full.txt", lire("en/llms.txt"))
        self.assertIn("### COM-E-01 — The CONTRACTOR must have a CSR approach", lire("en/llms-full.txt"))

    def test_page_references_commune(self):
        """Même liste sur /references/ et /en/references/ : titre dans la langue, adresse, citations."""
        import html as h
        import references
        refs = references.charger()["references"]
        fr, en = lire("references/index.html"), lire("en/references/index.html")
        for r in refs:
            self.assertIn(h.escape(r["url"]), fr, r["id"])
            self.assertIn(h.escape(r["url"]), en, r["id"])
            self.assertIn(h.escape(r["titre_fr"]), fr, r["id"])
            self.assertIn(h.escape(r["titre_en"]), en, r["id"])
        self.assertIn('href="../clausier/clauses/MAT-Q-01/"', fr)
        self.assertIn('href="../clausier/clauses/MAT-Q-01/"', en)
        self.assertIn('references/"', lire("index.html"))     # lien du pied de page
        self.assertIn('references/"', lire("en/index.html"))

    def test_404_en_lien_francais_vers_accueil(self):
        page = Page(SITE / "en/404.html")
        fr = [a["href"] for t, a in page.liens   # lien « Version française » du bandeau
              if t == "a" and a.get("lang") == "fr" and "bascule" not in a.get("class", "")]
        self.assertEqual(fr, ["/"])

    def test_libelles_en_couvrent_fr(self):
        """Chaque libellé français a son équivalent anglais, avec les mêmes paramètres {…}."""
        fr = clausier.load_yaml("i18n/fr.yml")
        en = clausier.load_yaml("i18n/en.yml")

        def feuilles(d, pre=""):
            for k, v in d.items():
                if isinstance(v, dict):
                    yield from feuilles(v, f"{pre}{k}.")
                else:
                    yield f"{pre}{k}", v

        def params(v):
            return {f for _, f, _, _ in string.Formatter().parse(v) if f} if isinstance(v, str) else type(v)

        en_f = dict(feuilles(en))
        for cle, v in feuilles(fr):
            self.assertIn(cle, en_f)
            self.assertEqual(params(en_f[cle]), params(v), cle)

    def test_cli_construit_les_deux_langues(self):
        out = TMP / "cli"
        build_site.main(["--out", str(out)])
        self.assertTrue((out / "index.html").exists())
        self.assertTrue((out / "en/clausier/index.html").exists())


if __name__ == "__main__":
    unittest.main()

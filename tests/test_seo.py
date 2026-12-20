# -*- coding: utf-8 -*-
"""Référencement : descriptions propres à chaque page, image de partage, fil d'Ariane."""
import json
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build_site  # noqa: E402
import clausier  # noqa: E402

TMP = Path(tempfile.mkdtemp(prefix="clausier-seo-"))
SITE = TMP / "site"
BASE = clausier.load_yaml("metadata.yml")["liens"]["site"]


def setUpModule():
    build_site.build_all(SITE)


def tearDownModule():
    shutil.rmtree(TMP, ignore_errors=True)


def pages():
    """(chemin relatif, html) des pages indexables."""
    for f in sorted(SITE.rglob("*.html")):
        t = f.read_text(encoding="utf-8")
        if 'name="robots" content="noindex"' not in t and f.name != "404.html":
            yield str(f.relative_to(SITE)), t


def meta(t, nom, attr="name"):
    m = re.search(rf'<meta {attr}="{nom}" content="([^"]*)"', t)
    return m.group(1) if m else None


class TestDescriptions(unittest.TestCase):
    def test_description_propre_a_chaque_page(self):
        langues = clausier.langues_site()
        defauts = {clausier.load_yaml(f"i18n/{lg}.yml")["description"] for lg in langues}
        accueils = {"index.html" if lg == "fr" else f"{lg}/index.html" for lg in langues}
        generiques = [rel for rel, t in pages() if rel not in accueils
                      and build_site.html.unescape(meta(t, "description")) in defauts]
        self.assertEqual(generiques, [])

    def test_longueur_des_descriptions(self):
        hors = [(rel, len(build_site.html.unescape(meta(t, "description")))) for rel, t in pages()
                if not 70 <= len(build_site.html.unescape(meta(t, "description"))) <= 165]
        self.assertEqual(hors, [])

    def test_fiche_decrit_le_contenu(self):
        t = (SITE / "clausier/clauses/CLD-Q-01/index.html").read_text(encoding="utf-8")
        self.assertIn("PUE", meta(t, "description"))
        self.assertGreater(len(meta(t, "description")), 90)


class TestPartage(unittest.TestCase):
    def test_image_de_partage(self):
        for rel, t in pages():
            img = meta(t, "og:image", "property")
            self.assertTrue(img and img.startswith(BASE), rel)
            self.assertTrue((SITE / img[len(BASE):]).is_file(), img)
            self.assertTrue(meta(t, "og:image:alt", "property"), rel)
            self.assertEqual(meta(t, "twitter:card"), "summary_large_image", rel)

    def test_image_selon_la_langue(self):
        fr = meta((SITE / "index.html").read_text(encoding="utf-8"), "og:image", "property")
        en = meta((SITE / "en/index.html").read_text(encoding="utf-8"), "og:image", "property")
        self.assertNotEqual(fr, en)


class TestFilAriane(unittest.TestCase):
    def test_fiche_porte_un_breadcrumblist(self):
        for rel in ("clausier/clauses/CLD-Q-01/index.html", "en/clausier/clauses/CLD-Q-01/index.html"):
            t = (SITE / rel).read_text(encoding="utf-8")
            blocs = [json.loads(b) for b in re.findall(r'<script type="application/ld\+json">(.*?)</script>', t, re.S)]
            types = [b.get("@type") for b in blocs] + [x.get("@type") for b in blocs for x in b.get("@graph", [])]
            self.assertIn("BreadcrumbList", types, rel)
            fil = next(x for b in blocs for x in [b, *b.get("@graph", [])] if x.get("@type") == "BreadcrumbList")
            self.assertEqual(len(fil["itemListElement"]), 3)
            self.assertTrue(all(i["item"].startswith(BASE) for i in fil["itemListElement"]))


def jsonld(t):
    return [json.loads(b) for b in re.findall(r'<script type="application/ld\+json">(.*?)</script>', t, re.S)]


class TestFaq(unittest.TestCase):
    def test_faq_balisee_dans_les_deux_langues(self):
        for rel in ("faq/index.html", "en/faq/index.html"):
            t = (SITE / rel).read_text(encoding="utf-8")
            faq = next(b for b in jsonld(t) if b.get("@type") == "FAQPage")
            questions = faq["mainEntity"]
            self.assertGreaterEqual(len(questions), 8, rel)
            self.assertEqual(len(questions), len(re.findall(r"<h2\b", t)), rel)
            for q in questions:
                self.assertTrue(q["name"].endswith("?"), q["name"])
                self.assertGreater(len(q["acceptedAnswer"]["text"]), 60, q["name"])
                self.assertNotIn("<", q["acceptedAnswer"]["text"])

    def test_faq_liee_depuis_chaque_page(self):
        for rel, t in pages():
            self.assertRegex(t, r'href="[^"]*faq/"', rel)

    def test_faq_anglaise_traduite(self):
        self.assertEqual(clausier.load_page_lang("site", "faq", "en")[2], "traduite")


def date_git(*chemins):
    import subprocess
    out = subprocess.run(["git", "log", "-1", "--format=%cs", "--", *chemins], cwd=ROOT,
                         capture_output=True, text=True).stdout.strip()
    return out


class TestDateDeMiseAJour(unittest.TestCase):
    def test_sitemap_porte_lastmod(self):
        xml = (SITE / "sitemap.xml").read_text(encoding="utf-8")
        urls = re.findall(r"<url>(.*?)</url>", xml)
        self.assertTrue(urls)
        self.assertTrue(all(re.search(r"<lastmod>\d{4}-\d{2}-\d{2}</lastmod>", u) for u in urls))

    def test_fiche_date_de_la_clause(self):
        attendu = date_git("content/clauses/cloud/CLD-Q-01.md")
        t = (SITE / "clausier/clauses/CLD-Q-01/index.html").read_text(encoding="utf-8")
        ld = next(b for b in jsonld(t) if b.get("@type") == "CreativeWork")
        self.assertEqual(ld["dateModified"], attendu)
        self.assertIn(f'<time datetime="{attendu}">', t)
        self.assertIn("Mis à jour le", t)
        en = (SITE / "en/clausier/clauses/CLD-Q-01/index.html").read_text(encoding="utf-8")
        self.assertIn("Updated on", en)
        attendu_en = max(attendu, date_git("content/en/clauses/cloud/CLD-Q-01.md"))
        self.assertIn(f'<time datetime="{attendu_en}">', en)

    def test_date_affichee_sur_chaque_page(self):
        sans = [rel for rel, t in pages() if '<time datetime="' not in t]
        self.assertEqual(sans, [])


if __name__ == "__main__":
    unittest.main()


class TestPlanDuSite(unittest.TestCase):
    """Plan du site HTML : version lisible du sitemap, que Chrome n'affiche plus mis en forme."""

    def urls_sitemap(self, prefixe):
        xml = (SITE / "sitemap.xml").read_text(encoding="utf-8")
        locs = re.findall(r"<loc>(.*?)</loc>", xml)
        if prefixe:
            return [u for u in locs if u.startswith(BASE + prefixe)]
        autres = tuple(BASE + f"{lg}/" for lg in clausier.langues_site()[1:])
        return [u for u in locs if not u.startswith(autres)]

    def test_plan_couvre_le_sitemap_de_sa_langue(self):
        for prefixe, fichier in (("", "plan-du-site/index.html"), ("en/", "en/plan-du-site/index.html"),
                                 ("nl/", "nl/plan-du-site/index.html")):
            with self.subTest(langue=prefixe or "fr"):
                t = (SITE / fichier).read_text(encoding="utf-8")
                liens = {BASE + prefixe + h for h in re.findall(r'<a href="\.\./([^"#]*)"', t)}
                manquants = [u for u in self.urls_sitemap(prefixe)
                             if u not in liens and u != BASE + prefixe + "plan-du-site/"]
                self.assertEqual(manquants, [])

    def test_plan_donne_les_dates(self):
        t = (SITE / "plan-du-site/index.html").read_text(encoding="utf-8")
        self.assertIn('href="../clausier/clauses/CLD-Q-01/"', t)
        self.assertGreater(t.count("<time datetime="), 100)
        self.assertIn("<h1>Plan du site</h1>", t)
        en = (SITE / "en/plan-du-site/index.html").read_text(encoding="utf-8")
        self.assertIn("<h1>Site map</h1>", en)

    def test_plan_dans_le_pied_de_page_et_le_sitemap(self):
        accueil = (SITE / "index.html").read_text(encoding="utf-8")
        self.assertIn('href="plan-du-site/">Plan du site</a>', accueil)
        en = (SITE / "en/index.html").read_text(encoding="utf-8")
        self.assertIn('href="../en/plan-du-site/">Site map</a>', en)
        xml = (SITE / "sitemap.xml").read_text(encoding="utf-8")
        self.assertIn(f"<loc>{BASE}plan-du-site/</loc>", xml)
        self.assertIn(f"<loc>{BASE}en/plan-du-site/</loc>", xml)


class TestDataGouv(unittest.TestCase):
    """Jeu de données publié sur data.gouv.fr : lié depuis l'accueil (JSON-LD) et la FAQ."""

    URL = clausier.load_yaml("metadata.yml")["liens"]["data_gouv"]

    def test_url_data_gouv(self):
        self.assertTrue(self.URL.startswith("https://www.data.gouv.fr/datasets/"))

    def test_dataset_same_as(self):
        for page in ("index.html", "en/index.html"):
            with self.subTest(page=page):
                t = (SITE / page).read_text(encoding="utf-8")
                ld = next(b for b in jsonld(t) if b.get("@type") == "Dataset")
                self.assertIn(self.URL, ld["sameAs"])

    def test_faq_lien(self):
        for page in ("faq/index.html", "en/faq/index.html"):
            with self.subTest(page=page):
                self.assertIn(f'href="{self.URL}"', (SITE / page).read_text(encoding="utf-8"))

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
        defauts = {clausier.load_yaml("i18n/fr.yml")["description"], clausier.load_yaml("i18n/en.yml")["description"]}
        generiques = [rel for rel, t in pages() if rel not in ("index.html", "en/index.html")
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


if __name__ == "__main__":
    unittest.main()

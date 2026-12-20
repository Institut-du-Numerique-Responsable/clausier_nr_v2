# -*- coding: utf-8 -*-
"""Livrables de la version néerlandaise : site publié, PDF et Excel sans --force.

Contrairement aux tests EN (bac à sable, deux clauses), ces tests lisent le dépôt réel : la
traduction NL est complète, donc la génération ne doit pas exiger force. PDF ignoré si
WeasyPrint ou poppler manquent.
"""
import importlib.util
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import openpyxl

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import build_excel  # noqa: E402
import build_pdf  # noqa: E402
import build_site  # noqa: E402
import clausier  # noqa: E402


def _outils_pdf():
    if not importlib.util.find_spec("weasyprint"):
        return False
    try:
        import weasyprint  # noqa: F401
    except OSError:
        return False
    return bool(shutil.which("pdftotext"))


class LivrablesNl(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="clausier-livrables-nl-"))
        cls.i18n = clausier.load_yaml("i18n/nl.yml")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_site_nl_complet(self):
        self.assertIn("nl", clausier.langues_site())
        site = self.tmp / "site"
        build_site.build_all(site)
        fiches = sorted((site / "nl/clausier/clauses").glob("*/index.html"))
        self.assertEqual(len(fiches), 102)
        for f in fiches:
            self.assertNotIn("noindex", f.read_text(encoding="utf-8"), f.parent.name)
        self.assertTrue((site / "assets/og-nl.png").is_file())

    @unittest.skipUnless(_outils_pdf(), "WeasyPrint ou pdftotext absent")
    def test_pdf_nl(self):
        pdf = build_pdf.build(self.tmp / "nl.pdf", lang="nl")   # sans force
        texte = subprocess.run(["pdftotext", str(pdf), "-"], capture_output=True, text=True,
                               check=True).stdout
        plat = re.sub(r"\s+", " ", texte)
        self.assertIn(self.i18n["titre_site"], plat)

    def test_excel_nl(self):
        xlsx = self.tmp / "nl.xlsx"
        build_excel.build(xlsx, lang="nl")   # sans force
        ws = openpyxl.load_workbook(xlsx).worksheets[0]
        meta = clausier.load_yaml("metadata.yml")
        attendu = self.i18n["bandeau"]["travaux"].format(lien=meta["contact"]["propositions"])
        self.assertEqual(ws["A2"].value, attendu)


if __name__ == "__main__":
    unittest.main()

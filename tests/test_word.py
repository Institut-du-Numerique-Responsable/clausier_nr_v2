# -*- coding: utf-8 -*-
"""Tests du document Word : clauses complètes, sommaire, crédits, reproductibilité."""
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import docx
from docx.oxml.ns import qn

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import build_excel  # noqa: E402
import build_word  # noqa: E402
import clausier  # noqa: E402


class TestWord(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="clausier-word-"))
        cls.docs = {lang: docx.Document(build_word.build(cls.tmp / f"{lang}.docx", lang=lang)[0])
                    for lang in clausier.langues_site()}

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_un_tableau_complet_par_clause(self):
        for lang, doc in self.docs.items():
            clauses = clausier.published(clausier.load_clauses(lang=lang))
            rows = {r["id"]: r for r in build_excel.Classeur(lang).rows_for(clauses)}
            vus = []
            for t in doc.tables:
                ident = t.cell(0, 0).text.split()[-1]
                vus.append(ident)
                self.assertEqual(t.cell(0, 1).text, rows[ident]["critere"])
                texte = [p.text for ligne in t.rows[1:] for p in ligne.cells[0].paragraphs]
                for champ in build_excel.CHAMPS:
                    for ligne in rows[ident][champ].split("\n"):
                        if ligne.strip():
                            self.assertIn(ligne.strip().removeprefix("• "), texte, f"{lang} {ident} {champ}")
            self.assertEqual(sorted(vus), sorted(rows), lang)

    def test_sommaire_sans_lien_mort(self):
        for lang, doc in self.docs.items():
            corps = doc.element.body
            ancres = [h.get(qn("w:anchor")) for h in corps.iter(qn("w:hyperlink")) if h.get(qn("w:anchor"))]
            signets = [b.get(qn("w:name")) for b in corps.iter(qn("w:bookmarkStart"))]
            self.assertTrue(ancres)
            self.assertEqual(ancres, signets, lang)

    def test_credits_et_licence(self):
        for lang, doc in self.docs.items():
            texte = "\n".join(p.text for p in doc.paragraphs)
            self.assertIn("Damien Vouzellaud", texte, lang)
            self.assertIn("Richard Bury", texte, lang)
            self.assertIn(clausier.load_yaml("metadata.yml", lang)["licence_contenu"]["attribution"], texte)

    def test_reproductible(self):
        build_word.build(self.tmp / "bis.docx")
        self.assertEqual((self.tmp / "bis.docx").read_bytes(), (self.tmp / "fr.docx").read_bytes())

    def test_traduction_incomplete_refusee(self):
        with mock.patch.object(build_excel, "exiger_traduction", side_effect=build_excel.TraductionIncomplete):
            with self.assertRaises(build_excel.TraductionIncomplete):
                build_word.build(self.tmp / "x.docx", lang="en")
        self.assertFalse((self.tmp / "x.docx").exists())


if __name__ == "__main__":
    unittest.main()

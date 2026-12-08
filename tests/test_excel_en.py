# -*- coding: utf-8 -*-
"""Tests du classeur Excel anglais : feuilles, en-têtes, formules, note d'adaptation.

Construit dans un bac à sable avec trois clauses traduites (COM-E-01, COM-E-03 adaptée,
IA-Q-06) ; force=True contourne le contrôle de traduction complète.
"""
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import openpyxl

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(Path(__file__).parent))
import build_excel  # noqa: E402
import clausier  # noqa: E402
from test_traduction import BacASable  # noqa: E402

TMP = Path(tempfile.mkdtemp(prefix="clausier-excel-en-"))
XLSX = TMP / "en.xlsx"
BAC = BacASable()
RETENUES = ["COM-E-01", "COM-E-03", "IA-Q-06"]


def setUpModule():
    BAC.__enter__()
    BAC.ecrire_en("COM-E-01", titre="The CONTRACTOR must have a CSR approach")
    dest = BAC.ecrire_en("COM-E-03", titre="An adapted clause", entete_sup="adaptation: true\n")
    dest.write_text(dest.read_text(encoding="utf-8")
                    + "## Adaptation note\n\nThe French RGAA is replaced by EN 301 549.\n", encoding="utf-8")
    BAC.ecrire_en("IA-Q-06", titre="Model frugality")
    build_excel.build(XLSX, preselect=RETENUES, lang="en", force=True)
    build_excel.build(TMP / "fr.xlsx", preselect=RETENUES)


def tearDownModule():
    BAC.__exit__(None, None, None)
    shutil.rmtree(TMP, ignore_errors=True)


def entetes(ws, row=1):
    return [c.value for c in ws[row]]


class TestClasseurEn(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.wb = openpyxl.load_workbook(XLSX)

    def test_feuilles_en(self):
        self.assertEqual(self.wb.sheetnames, ["Overview", "Catalogue", "Selection", "Selected clauses",
                                              "Glossary", "References", "Credits", "Data"])
        self.assertEqual(self.wb["Data"].sheet_state, "hidden")

    def test_entetes_en(self):
        h = entetes(self.wb["Catalogue"])
        self.assertEqual(h[:9], ["ID", "Criterion", "Comments", "Requirements", "Deliverables", "Questions",
                                 "Level 1 (Must have)", "Level 2 (Nice to have)", "Adaptation note"])
        self.assertIn("Sub-segment", h)
        self.assertEqual(entetes(self.wb["Selection"], 3), ["ID", "Segment", "Sub-segment", "Part",
                                                             "Clause", "Select", "Rank"])

    def test_colonne_adaptation_note(self):
        ws = self.wb["Catalogue"]
        col = entetes(ws).index("Adaptation note") + 1
        par_id = {ws.cell(r, 1).value: ws.cell(r, col).value for r in range(2, ws.max_row + 1)}
        self.assertEqual(par_id["COM-E-03"], "The French RGAA is replaced by EN 301 549.")
        self.assertIn(par_id["COM-E-01"], (None, ""))
        self.assertIn("Adaptation note", entetes(self.wb["Selected clauses"], 2))
        fr = openpyxl.load_workbook(TMP / "fr.xlsx")
        self.assertNotIn("Adaptation note", entetes(fr["Catalogue"]))
        self.assertNotIn("Note d'adaptation", entetes(fr["Catalogue"]))

    def test_texte_traduit(self):
        ws = self.wb["Catalogue"]
        par_id = {ws.cell(r, 1).value: ws.cell(r, 2).value for r in range(2, ws.max_row + 1)}
        self.assertEqual(par_id["COM-E-01"], "The CONTRACTOR must have a CSR approach")
        self.assertEqual(len(par_id), len(clausier.published(clausier.load_clauses())))

    def test_selection_et_formules_en(self):
        ws = self.wb["Selection"]
        dv = ws.data_validations.dataValidation[0]
        self.assertEqual(dv.formula1, '"Yes,No"')
        self.assertTrue(str(ws["G4"].value).startswith('=IF(F4="Yes"'))
        self.assertIn('"Yes")', ws["C2"].value)
        self.assertIn("'Selection'!", self.wb["Selected clauses"]["B3"].value)
        self.assertIn("'Data'!", self.wb["Selected clauses"]["C3"].value)

    def test_textes_fixes_en_anglais(self):
        texte = " ".join(str(c.value) for n in ("Overview", "Credits", "Selection", "Selected clauses",
                                                "References")
                         for row in self.wb[n].iter_rows() for c in row if isinstance(c.value, str)
                         and not c.value.startswith("="))
        for mot in ("Présentation", "Choisissez", "Retenir", "Crédits", "Feuille", "À citer"):
            self.assertNotIn(mot, texte)
        self.assertIn("Selected clauses", texte)

    @unittest.skipUnless(shutil.which("soffice"), "LibreOffice absent")
    def test_formules_selection_recalcul_libreoffice_en(self):
        out = TMP / "lo"
        subprocess.run(["soffice", "--headless", "--convert-to", "xlsx", "--outdir", str(out), str(XLSX)],
                       check=True, capture_output=True, timeout=180)
        wb = openpyxl.load_workbook(out / XLSX.name, data_only=True)
        self.assertEqual(wb["Selection"]["C2"].value, 3)
        ret = wb["Selected clauses"]
        self.assertEqual([ret.cell(r, 2).value for r in range(3, 6)], RETENUES)
        self.assertEqual(ret["C3"].value, "The CONTRACTOR must have a CSR approach")
        col = entetes(ret, 2).index("Adaptation note") + 1
        self.assertEqual(ret.cell(4, col).value, "The French RGAA is replaced by EN 301 549.")
        erreurs = [c.coordinate for ws in wb for row in ws.iter_rows() for c in row
                   if isinstance(c.value, str) and c.value.startswith("#")]
        self.assertEqual(erreurs, [])


class TestGarde(unittest.TestCase):
    def test_refuse_traduction_manquante(self):
        """Une clause sans traduction suffit à refuser (indépendant de l'avancement réel)."""
        fichier = next(clausier.CONTENT.joinpath("en/clauses").rglob("COM-E-01.md"))
        sauve = fichier.read_text(encoding="utf-8")
        fichier.unlink()
        try:
            with self.assertRaises(build_excel.TraductionIncomplete):
                build_excel.build(TMP / "x.xlsx", lang="en")
        finally:
            fichier.write_text(sauve, encoding="utf-8")
        self.assertFalse((TMP / "x.xlsx").exists())

    def test_refuse_traduction_perimee(self):
        BAC.ecrire_en("IA-Q-06", titre="Model frugality", empreinte_ok=False)
        try:
            with self.assertRaises(build_excel.TraductionIncomplete) as ctx:
                build_excel.build(TMP / "y.xlsx", lang="en")
            self.assertIn("périmé", str(ctx.exception))
        finally:
            BAC.ecrire_en("IA-Q-06", titre="Model frugality")
        self.assertFalse((TMP / "y.xlsx").exists())

    def test_refuse_libelles_incomplets(self):
        """Une clé du bloc excel présente en français mais absente en anglais : refus explicite."""
        en = clausier.DATA / "i18n/en.yml"
        sauve = en.read_text(encoding="utf-8")
        en.write_text(sauve.replace('    aide_titre: "Select this clause?"\n', ""), encoding="utf-8")
        try:
            with self.assertRaises(build_excel.TraductionIncomplete) as ctx:
                build_excel.build(TMP / "z.xlsx", lang="en", force=True)
            self.assertIn("selection.aide_titre", str(ctx.exception))
        finally:
            en.write_text(sauve, encoding="utf-8")

    def test_credits_sans_espace_francaise(self):
        texte = " ".join(str(c.value) for row in openpyxl.load_workbook(XLSX)["Credits"].iter_rows()
                         for c in row if c.value)
        self.assertNotIn(" ; ", texte)

    def test_nom_de_feuille_avec_apostrophe(self):
        self.assertEqual(build_excel.cite_feuille("Owner's clauses"), "'Owner''s clauses'")

    def test_nom_de_fichier_par_langue(self):
        self.assertEqual(build_excel.sortie("fr").name, "Clausier-Numerique-Responsable-V2.xlsx")
        self.assertEqual(build_excel.sortie("en").name, "Sustainable-IT-Procurement-Clause-Book-V2.xlsx")


if __name__ == "__main__":
    unittest.main()

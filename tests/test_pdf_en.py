# -*- coding: utf-8 -*-
"""Tests du PDF anglais (WeasyPrint) : balisage, clauses, sommaire, mentions, garde-fou.

Construit une fois, dans un bac à sable (deux clauses traduites, force=True). Ignoré si
WeasyPrint ou poppler (pdftotext, pdfinfo, pdffonts) manquent.
"""
import importlib.util
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(Path(__file__).parent))
import clausier  # noqa: E402
from test_traduction import BacASable  # noqa: E402

def _outils():
    """WeasyPrint importable (bibliothèques Pango présentes) et poppler installé."""
    if not importlib.util.find_spec("weasyprint"):
        return False
    try:
        import weasyprint  # noqa: F401  (OSError si Pango manque)
    except OSError:
        return False
    return all(shutil.which(o) for o in ("pdftotext", "pdfinfo", "pdffonts"))


OUTILS = _outils()
TMP = Path(tempfile.mkdtemp(prefix="clausier-pdf-en-"))
PDF = TMP / "en.pdf"
BAC = BacASable()
TEXTE = ""


def setUpModule():
    global TEXTE
    if not OUTILS:
        if os.environ.get("CI"):   # en CI, un outil manquant est une erreur, pas un test ignoré
            raise RuntimeError("WeasyPrint (Pango) ou poppler absent du runner CI")
        return
    import build_pdf
    BAC.__enter__()
    BAC.ecrire_en("COM-E-01", titre="The CONTRACTOR must have a CSR approach")
    dest = BAC.ecrire_en("COM-E-03", titre="An adapted clause", entete_sup="adaptation: true\n")
    dest.write_text(dest.read_text(encoding="utf-8")
                    + "## Adaptation note\n\nThe French RGAA is replaced by EN 301 549.\n", encoding="utf-8")
    build_pdf.build(PDF, force=True)
    TEXTE = subprocess.run(["pdftotext", "-layout", str(PDF), "-"], capture_output=True, text=True,
                           check=True).stdout


def tearDownModule():
    if OUTILS:
        BAC.__exit__(None, None, None)
    shutil.rmtree(TMP, ignore_errors=True)


def objets_pdf():
    """Octets du PDF, flux compressés (dont les flux d'objets) décompressés à la suite."""
    import zlib
    brut = PDF.read_bytes()
    morceaux = [brut]
    for m in re.finditer(rb"stream\r?\n", brut):
        try:
            morceaux.append(zlib.decompressobj().decompress(brut[m.end():m.end() + 2_000_000]))
        except zlib.error:
            pass
    return b"\n".join(morceaux)


class Cellules(HTMLParser):
    """Texte de chaque cellule <td> et de chaque note d'adaptation."""

    def __init__(self):
        super().__init__()
        self.cellules, self._pile = [], []

    def handle_starttag(self, tag, attrs):
        if tag == "td" or (tag == "aside" and "adaptation" in (dict(attrs).get("class") or "")):
            self._pile.append([])

    def handle_data(self, data):
        for p in self._pile:
            p.append(data)

    def handle_endtag(self, tag):
        if tag in ("td", "aside") and self._pile:
            self.cellules.append("".join(self._pile.pop()).strip())


@unittest.skipUnless(OUTILS, "WeasyPrint ou poppler absent")
class TestPdfEn(unittest.TestCase):
    def test_pdf_genere_et_balise(self):
        info = subprocess.run(["pdfinfo", str(PDF)], capture_output=True, text=True, check=True).stdout
        self.assertRegex(info, r"Tagged:\s+yes")
        self.assertRegex(info, r"Page size:\s+595\.\d+ x 841\.\d+ pts \(A4\)")
        self.assertRegex(info, r"Title:\s+Sustainable IT Procurement Clause Book")
        self.assertTrue(re.search(rb"/Lang\s*\(en\)", objets_pdf()), "langue du document absente")

    def test_signets_et_pdf_ua(self):
        objets = objets_pdf()
        self.assertIn(b"/Outlines", objets)
        self.assertRegex(objets, rb"pdfuaid:part[^0-9]{0,4}1")
        nb_chapitres = 3 + len(clausier.load_yaml("segments.yml", "en")["segments"]) + 3
        titres = re.findall(rb"/Title\s*\(", objets)
        self.assertGreaterEqual(len(titres), nb_chapitres)

    def test_tables_de_niveaux_legendees(self):
        import build_pdf
        html = build_pdf.document(force=True)
        self.assertEqual(len(re.findall(r'<table class="niveaux[^"]*"[^>]*><caption', html)),
                         len(re.findall(r'<table class="niveaux', html)))

    def test_polices_libres_embarquees(self):
        polices = subprocess.run(["pdffonts", str(PDF)], capture_output=True, text=True, check=True).stdout
        lignes = polices.splitlines()[2:]
        self.assertTrue(any("Carlito" in ligne for ligne in lignes), polices)
        # colonnes : name type encoding emb sub uni object ID ; « emb » = 5e en partant de la fin
        self.assertEqual([ligne.split()[0] for ligne in lignes if ligne.split()[-5] != "yes"], [], polices)
        self.assertTrue(all("Carlito" in ligne for ligne in lignes), polices)

    def test_toutes_les_clauses_presentes(self):
        for c in clausier.published(clausier.load_clauses(lang="en")):
            self.assertIn(c.id, TEXTE, c.id)
        self.assertIn("The CONTRACTOR must have a CSR approach", TEXTE)

    def test_aucune_rubrique_vide(self):
        import build_pdf
        p = Cellules()
        p.feed(build_pdf.document(force=True))
        self.assertGreater(len(p.cellules), 300)
        self.assertEqual([i for i, t in enumerate(p.cellules) if not t], [])

    def test_note_adaptation_sous_le_tableau(self):
        import build_pdf
        html = build_pdf.document(force=True)
        self.assertRegex(html, r'</table>\s*<aside class="adaptation"[^>]*>.*EN 301 549', )
        self.assertIn("EN 301 549", TEXTE)

    def test_sommaire_avec_numeros(self):
        sommaire = TEXTE.split("Contents", 1)[1][:4000]
        for titre in ("Glossary", "Acknowledgements"):
            self.assertRegex(sommaire, rf"{titre}[ .]*\s(\d+)\n", titre)
        numeros = [int(n) for n in re.findall(r"[ .]\s*(\d+)\n", sommaire)[:8]]
        self.assertEqual(numeros, sorted(numeros))
        self.assertGreater(numeros[-1], 5)

    def test_mention_licence_et_traduction(self):
        self.assertIn("CC BY 4.0", TEXTE)
        self.assertIn("The French version prevails", TEXTE)
        self.assertRegex(TEXTE, r"English translation and\s+international adaptation")

    def test_chapitres_par_segment_en_signets(self):
        import build_pdf
        html = build_pdf.document(force=True)
        segs = clausier.load_yaml("segments.yml", "en")["segments"]
        self.assertEqual(len(re.findall(r'<h1 class="chapitre segment"', html)), len(segs))


@unittest.skipUnless(OUTILS, "WeasyPrint ou poppler absent")
class TestGardePdf(unittest.TestCase):
    def test_clause_sans_marqueur_refusee(self):
        """Un segment traduit qui perd un marqueur de section ne fait pas disparaître de clauses."""
        import build_pdf
        dest = clausier.CONTENT / "en/segments/cloud.md"
        dest.parent.mkdir(parents=True, exist_ok=True)
        fr = (clausier.CONTENT / "segments/cloud.md").read_text(encoding="utf-8")
        corps = re.sub(r'<!-- clauses section="3\.3" -->', "", fr.split("---", 2)[2])
        dest.write_text("---\ntraduction:\n  source_sha256: '" + "0" * 64 + "'\n  date: '2026-12-08'\n---"
                        + corps, encoding="utf-8")
        try:
            with self.assertRaisesRegex(ValueError, "CLD-E-01"):
                build_pdf.document(force=True)
        finally:
            dest.unlink()

    def test_refuse_traduction_incomplete(self):
        import build_excel
        import build_pdf
        fichier = next(clausier.CONTENT.joinpath("en/clauses").rglob("COM-E-01.md"))
        sauve = fichier.read_text(encoding="utf-8")
        fichier.unlink()
        try:
            with self.assertRaises(build_excel.TraductionIncomplete):
                build_pdf.build(TMP / "x.pdf")
        finally:
            fichier.write_text(sauve, encoding="utf-8")
        self.assertFalse((TMP / "x.pdf").exists())

    def test_sortie_par_defaut(self):
        import build_pdf
        self.assertEqual(build_pdf.sortie("en").name, "sustainable-it-procurement-clause-book-v2.pdf")


if __name__ == "__main__":
    unittest.main()


class TestRelease(unittest.TestCase):
    def test_release_joint_le_pdf_anglais(self):
        """La Release jointe au tag porte le PDF anglais sous son nom fixe, lien de la page INR."""
        wf = (ROOT / ".github/workflows/publication.yml").read_text(encoding="utf-8")
        import yaml
        yaml.safe_load(wf)   # un workflow invalide ne se déclenche pas : aucune Release
        self.assertIn("libpango-1.0-0", wf)
        # une traduction périmée ne doit pas empêcher la Release française (PDF V2, site)
        etape = wf.split("build_pdf.py")[0].rsplit("- name:", 1)[1]
        self.assertIn("continue-on-error: true", etape)
        # toutes les langues traduites présentes (content/<lang>/), nom fixe lu dans data/i18n/
        self.assertIn("for l in en nl de", wf)
        self.assertIn("python scripts/validate.py --lang $l", wf)
        self.assertIn("build_pdf.sortie('$l').name", wf)
        self.assertIn("python scripts/build_pdf.py --lang $l --out dist/release/", wf)

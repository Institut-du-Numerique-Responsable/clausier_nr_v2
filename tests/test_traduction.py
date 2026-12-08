# -*- coding: utf-8 -*-
"""Tests de la traduction anglaise : chargeur, empreintes, états."""
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import clausier  # noqa: E402


class BacASable:
    """Copie de content/ et data/ dans un dossier temporaire, le temps d'un test."""

    def __enter__(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="clausier-trad-"))
        shutil.copytree(ROOT / "content", self.tmp / "content")
        shutil.copytree(ROOT / "data", self.tmp / "data")
        self.anciens = clausier.CONTENT, clausier.DATA
        clausier.CONTENT, clausier.DATA = self.tmp / "content", self.tmp / "data"
        return self

    def __exit__(self, *exc):
        clausier.CONTENT, clausier.DATA = self.anciens
        shutil.rmtree(self.tmp, ignore_errors=True)

    def fr(self, ident):
        return next(clausier.CONTENT.joinpath("clauses").rglob(f"{ident}.md"))

    def ecrire_en(self, ident, titre="An English title", empreinte_ok=True, corps=None,
                  entete_sup=""):
        src = self.fr(ident)
        segment = src.parent.name
        sha = clausier.empreinte(src) if empreinte_ok else "0" * 64
        if corps is None:
            fr = clausier.parse_clause(src)
            en_titres = {r["titre"]: r for r in clausier.load_yaml("colonnes.yml")["rubriques"]}
            champs_en = {r["champ"]: r["titre"] for r in clausier.load_yaml("colonnes.yml", "en")["rubriques"]}
            corps = "".join(f"## {champs_en[en_titres[t]['champ']]}\n\nText.\n\n" for t, _ in fr.rubriques)
            corps += "".join(f"[^{n}]: Note.\n" for n in fr.notes)
            if fr.notes:
                corps = corps.replace("Text.", "Text" + "".join(f"[^{n}]" for n in fr.notes) + ".", 1)
        dest = clausier.CONTENT / "en/clauses" / segment / f"{ident}.md"
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(f"---\nid: {ident}\ntitre: {titre}\n{entete_sup}traduction:\n"
                        f"  source_sha256: '{sha}'\n  date: '2026-12-08'\n---\n\n# {titre}\n\n{corps}",
                        encoding="utf-8")
        return dest


def clause(clauses, ident):
    return next(c for c in clauses if c.id == ident)


class TestChargeur(unittest.TestCase):
    def test_clause_traduite_fusionne_structure_fr(self):
        with BacASable() as b:
            b.ecrire_en("COM-E-01", titre="The CONTRACTOR must have a CSR approach")
            c = clause(clausier.load_clauses(lang="en"), "COM-E-01")
            self.assertEqual((c.lang, c.etat, c["segment"], c["section"], c["titre"]),
                             ("en", "traduite", "commun", "1.2", "The CONTRACTOR must have a CSR approach"))
            self.assertIn("exigences", c.par_champ)
            self.assertEqual(c.par_champ["exigences"], "Text.")

    def test_clause_absente_repli_francais(self):
        with BacASable():
            c = clause(clausier.load_clauses(lang="en"), "COM-E-02")
            self.assertEqual((c.lang, c.etat), ("fr", "non_traduite"))
            self.assertIn("exigences", c.par_champ)

    def test_clause_perimee_apres_correction_du_francais(self):
        with BacASable() as b:
            b.ecrire_en("COM-E-01")
            self.assertEqual(clause(clausier.load_clauses(lang="en"), "COM-E-01").etat, "traduite")
            src = b.fr("COM-E-01")
            src.write_text(src.read_text(encoding="utf-8").replace("démarche RSE", "démarche RSE formalisée", 1),
                           encoding="utf-8")
            self.assertEqual(clause(clausier.load_clauses(lang="en"), "COM-E-01").etat, "perimee")

    def test_titre_absent_garde_le_titre_francais(self):
        with BacASable() as b:
            b.ecrire_en("COM-E-01").write_text(
                b.ecrire_en("COM-E-01").read_text(encoding="utf-8").replace("titre: An English title\n", ""),
                encoding="utf-8")
            self.assertEqual(clause(clausier.load_clauses(lang="en"), "COM-E-01")["titre"],
                             "Le TITULAIRE doit avoir une démarche RSE")

    def test_langue_inconnue_refusee(self):
        with self.assertRaises(ValueError):
            clausier.load_clauses(lang="de")
        with self.assertRaises(ValueError):
            clausier.load_page_lang("pages", "approche", "de")

    def test_ordre_et_nombre_identiques(self):
        with BacASable() as b:
            b.ecrire_en("COM-E-01")
            self.assertEqual([c.id for c in clausier.load_clauses(lang="en")],
                             [c.id for c in clausier.load_clauses()])

    def test_empreinte_ignore_fins_de_ligne(self):
        tmp = Path(tempfile.mkdtemp())
        try:
            (tmp / "a").write_bytes(b"a\r\nb")
            (tmp / "b").write_bytes(b"a\nb")
            self.assertEqual(clausier.empreinte(tmp / "a"), clausier.empreinte(tmp / "b"))
            self.assertEqual(len(clausier.empreinte(tmp / "a")), 64)
        finally:
            shutil.rmtree(tmp)

    def test_francais_inchange(self):
        cs = clausier.load_clauses()
        self.assertEqual(len(cs), 102)
        self.assertTrue(all(c.lang == "fr" and c.etat == "fr" for c in cs))
        self.assertEqual(clause(cs, "COM-E-01").par_champ["exigences"],
                         clause(cs, "COM-E-01").rubrique("Description / Spécifications de l'exigence"))

    def test_load_yaml_anglais_avec_repli(self):
        self.assertEqual(clausier.load_yaml("colonnes.yml", "en")["champs"]["livrables"], "Deliverables")
        self.assertEqual(clausier.load_yaml("segments.yml", "en"), clausier.load_yaml("segments.yml"))

    def test_page_repli_et_etats(self):
        with BacASable():
            meta, body, etat = clausier.load_page_lang("pages", "approche", "en")
            self.assertEqual(etat, "non_traduite")
            self.assertTrue(body)
            src = clausier.CONTENT / "pages/approche.md"
            dest = clausier.CONTENT / "en/pages/approche.md"
            dest.parent.mkdir(parents=True)
            dest.write_text(f"---\ntraduction:\n  source_sha256: '{clausier.empreinte(src)}'\n"
                            "  date: '2026-12-08'\n---\n\nApproach.\n", encoding="utf-8")
            self.assertEqual(clausier.load_page_lang("pages", "approche", "en")[1:], ("Approach.", "traduite"))
            src.write_text(src.read_text(encoding="utf-8") + "\nAjout.\n", encoding="utf-8")
            self.assertEqual(clausier.load_page_lang("pages", "approche", "en")[2], "perimee")
            self.assertEqual(clausier.load_page_lang("pages", "approche", "fr")[2], "fr")

    def test_etat_yaml(self):
        with BacASable():
            self.assertEqual(clausier.etat_yaml("lexique.yml"), "non_traduite")
            sha = clausier.empreinte(clausier.DATA / "lexique.yml")
            (clausier.DATA / "en").mkdir(exist_ok=True)
            (clausier.DATA / "en/lexique.yml").write_text(
                f"traduction:\n  source_sha256: '{sha}'\n  date: '2026-12-08'\ntermes: []\n", encoding="utf-8")
            self.assertEqual(clausier.etat_yaml("lexique.yml"), "traduite")
            (clausier.DATA / "lexique.yml").write_text("termes: []\n", encoding="utf-8")
            self.assertEqual(clausier.etat_yaml("lexique.yml"), "perimee")


if __name__ == "__main__":
    unittest.main()

# -*- coding: utf-8 -*-
"""Tests de la liste commune des références citées (data/references-citees.yml).

Chaque adresse citée dans le contenu (clauses, introductions de segments et pages, en
français et en anglais, lexiques, sources du V2) doit figurer dans la liste, avec un titre
français et un titre anglais ; chaque référence de la liste doit être citée quelque part.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import references  # noqa: E402


class TestReferences(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.donnees = references.charger()
        cls.cites = references.liens_cites()

    def test_chaque_lien_cite_est_repertorie(self):
        connus = {u for r in self.donnees["references"] for u in references.adresses(r)}
        manquants = sorted(u for u in self.cites if u not in connus)
        self.assertEqual(manquants, [], "adresses citées absentes de data/references-citees.yml")

    def test_chaque_reference_est_citee(self):
        orphelines = [r["id"] for r in self.donnees["references"] if not references.citations(r, self.cites)]
        self.assertEqual(orphelines, [])

    def test_titres_bilingues_et_categories(self):
        cats = {c["id"] for c in self.donnees["categories"]}
        ids = [r["id"] for r in self.donnees["references"]]
        self.assertEqual(len(ids), len(set(ids)), "identifiants en double")
        for r in self.donnees["references"]:
            with self.subTest(r["id"]):
                self.assertTrue(r.get("titre_fr") and r.get("titre_en"))
                self.assertIn(r["categorie"], cats)
                self.assertTrue(r["url"].startswith("https://"))

    def test_citations_d_une_clause_et_d_une_note_anglaise(self):
        par_id = {r["id"]: r for r in self.donnees["references"]}
        energy = references.citations(par_id["energy-star"], self.cites)
        self.assertIn(("fr", "MAT-Q-01"), energy)
        ai_act = references.citations(par_id["ai-act"], self.cites)
        self.assertIn(("fr", "ia"), ai_act)   # citée par son nom, sans lien, dans le segment IA
        # règlement délégué cité par son numéro dans la note française de MAT-Q-04
        self.assertIn(("fr", "MAT-Q-04"), references.citations(par_id["delegue-2023-1669"], self.cites))
        self.assertIn(("fr", "DEV-E-04"), references.citations(par_id["rgaa"], self.cites))

    def test_motifs_valides(self):
        import re
        for r in self.donnees["references"]:
            for m in r.get("motifs") or []:
                re.compile(m)

    def test_motifs_hors_en_tete(self):
        """Les motifs portent sur le texte, pas sur l'en-tête YAML (journal de modifications)."""
        self.assertFalse(any(t.lstrip().startswith("---") for _, _, t in references._textes()))

    def test_licences_hors_liste(self):
        self.assertFalse(any("creativecommons.org" in u for u in self.cites))


if __name__ == "__main__":
    unittest.main()

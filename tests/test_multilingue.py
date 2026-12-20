# -*- coding: utf-8 -*-
"""Tests de la chaîne multilingue : langues du site, pays, bandeau « travaux en cours »."""
import sys
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(Path(__file__).parent))
import clausier  # noqa: E402
from test_traduction import BacASable  # noqa: E402


def ecrire_langues(**valeurs):
    """Remplace des clés de data/langues.yml (dans le bac à sable)."""
    f = clausier.DATA / "langues.yml"
    data = yaml.safe_load(f.read_text(encoding="utf-8"))
    data.update(valeurs)
    f.write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")


class TestLangues(unittest.TestCase):
    def test_langues_connues(self):
        self.assertEqual(clausier.LANGUES, ("fr", "en", "nl", "de"))

    def test_langues_site_par_defaut(self):
        self.assertEqual(clausier.langues_site(), ("fr", "en"))

    def test_langue_site_sans_i18n(self):
        with BacASable():
            ecrire_langues(site=["fr", "en", "nl"])
            with self.assertRaisesRegex(ValueError, "i18n/nl.yml"):
                clausier.langues_site()

    def test_francais_premier(self):
        with BacASable():
            ecrire_langues(site=["en", "fr"])
            with self.assertRaisesRegex(ValueError, "fr"):
                clausier.langues_site()

    def test_langue_inconnue(self):
        with BacASable():
            ecrire_langues(site=["fr", "it"])
            with self.assertRaisesRegex(ValueError, "it"):
                clausier.langues_site()

    def test_pays(self):
        self.assertEqual(clausier.pays("de"), {"LU": "Luxemburg", "DE": "Deutschland", "CH": "Schweiz"})
        self.assertEqual(list(clausier.pays("de")), ["LU", "DE", "CH"])
        self.assertEqual(clausier.pays("nl"), {"BE": "België"})
        self.assertEqual(clausier.pays("en"), {})

    def test_bandeau_travaux(self):
        self.assertTrue(clausier.bandeau_travaux("nl"))
        self.assertTrue(clausier.bandeau_travaux("de"))
        self.assertFalse(clausier.bandeau_travaux("en"))
        self.assertFalse(clausier.bandeau_travaux("fr"))

    def test_reglages_hors_dates(self):
        # data/langues.yml est un réglage : basculer le bandeau ne date pas le contenu
        self.assertNotIn("data/langues.yml", clausier._dates_git())


if __name__ == "__main__":
    unittest.main()

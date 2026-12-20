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
import validate  # noqa: E402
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


NOTE = "## Adaptation note\n\n{texte}\n\nSource : https://www.ejustice.just.fgov.be/\n"


class TestValidationPays(unittest.TestCase):
    """Clause adaptée d'une langue à pays (nl) : adaptation_pays, relecture, sous-parties."""

    def erreurs(self, entete, note):
        with BacASable() as bac:
            dest = bac.ecrire_en("COM-E-03", titre="Een titel", lang="nl",
                                 entete_sup="adaptation: true\n" + entete)
            dest.write_text(dest.read_text(encoding="utf-8") + NOTE.format(texte=note), encoding="utf-8")
            return validate.check("nl")[1]

    def test_nl_adaptation_sans_pays(self):
        err = self.erreurs("relecture: a_faire\n", "### België\n\nWet van 17 juni 2016.")
        self.assertTrue(any("adaptation_pays" in m for m in err), err)

    def test_nl_sans_relecture(self):
        err = self.erreurs("adaptation_pays: [BE]\n", "### België\n\nWet van 17 juni 2016.")
        self.assertTrue(any("relecture" in m for m in err), err)

    def test_nl_pays_hors_langue(self):
        err = self.erreurs("adaptation_pays: [CH]\nrelecture: a_faire\n", "### België\n\nTekst.")
        self.assertTrue(any("CH" in m for m in err), err)

    def test_nl_note_sans_sous_partie(self):
        err = self.erreurs("adaptation_pays: [BE]\nrelecture: a_faire\n", "Wet van 17 juni 2016.")
        self.assertTrue(any("### België" in m for m in err), err)

    def test_nl_adaptation_valide(self):
        err = self.erreurs("adaptation_pays: [BE]\nrelecture: a_faire\n", "### België\n\nWet van 17 juni 2016.")
        self.assertEqual(err, [])

    def test_relecture_valeur_inconnue(self):
        err = self.erreurs("adaptation_pays: [BE]\nrelecture: ok\n", "### België\n\nTekst.")
        self.assertTrue(any("en-tête invalide" in m for m in err), err)

    def test_en_inchange(self):
        self.assertEqual(validate.check("en")[1], [])


if __name__ == "__main__":
    unittest.main()

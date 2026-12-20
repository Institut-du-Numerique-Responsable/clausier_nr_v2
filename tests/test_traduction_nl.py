# -*- coding: utf-8 -*-
"""Tests du squelette néerlandais : libellés d'interface et contrôle des chiffres."""
import sys
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))
import clausier  # noqa: E402
import controle_chiffres  # noqa: E402
from test_traduction import BacASable  # noqa: E402


def a_plat(d, prefixe=""):
    cles = set()
    for k, v in d.items():
        cle = f"{prefixe}{k}"
        cles.add(cle)
        if isinstance(v, dict):
            cles |= a_plat(v, cle + ".")
    return cles


def charger(lang):
    return yaml.safe_load((ROOT / "data/i18n" / f"{lang}.yml").read_text(encoding="utf-8"))


class TestSquelette(unittest.TestCase):
    def test_cles_i18n_nl(self):
        manquantes = a_plat(charger("en")) - a_plat(charger("nl"))
        self.assertEqual(manquantes, set())
        self.assertEqual(clausier.cles_i18n_manquantes("nl"), [])

    def test_controle_chiffres_detecte(self):
        with BacASable() as b:
            fr = clausier.parse_clause(b.fr("MAT-Q-12"))
            titres = {r["titre"]: r["champ"] for r in clausier.load_yaml("colonnes.yml")["rubriques"]}
            nl = {r["champ"]: r["titre"] for r in clausier.load_yaml("colonnes.yml", "en")["rubriques"]}
            corps = "".join(f"## {nl[titres[t]]}\n\n{md.replace('< 20%', '< 30 %')}\n\n" for t, md in fr.rubriques)
            self.assertIn("30 %", corps)
            b.ecrire_en("MAT-Q-12", titre="Titel", corps=corps, lang="nl")
            res = controle_chiffres.ecarts("nl")
            self.assertIn("MAT-Q-12", [e[0] for e in res])
            ident, absents, ajoutes = next(e for e in res if e[0] == "MAT-Q-12")
            self.assertIn("20", absents)
            self.assertIn("30", ajoutes)

    def test_controle_chiffres_sans_ecart(self):
        with BacASable() as b:
            fr = clausier.parse_clause(b.fr("MAT-Q-12"))
            titres = {r["titre"]: r["champ"] for r in clausier.load_yaml("colonnes.yml")["rubriques"]}
            nl = {r["champ"]: r["titre"] for r in clausier.load_yaml("colonnes.yml", "en")["rubriques"]}
            corps = "".join(f"## {nl[titres[t]]}\n\n{md.replace('50%', '50 %')}\n\n" for t, md in fr.rubriques)
            b.ecrire_en("MAT-Q-12", titre="Titel", corps=corps, lang="nl")
            self.assertEqual(controle_chiffres.ecarts("nl"), [])


if __name__ == "__main__":
    unittest.main()

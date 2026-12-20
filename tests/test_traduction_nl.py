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
import controle_sources  # noqa: E402
import validate  # noqa: E402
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


class TestControleSources(unittest.TestCase):
    def test_adresses_extraites(self):
        donnees = {
            "termes": [{"fr": "x", "nl": "y", "note": "https://hors-sources.example"}],
            "adaptations": [
                {"reference_fr": "A", "sources": ["https://a.example/1", "https://b.example/2"],
                 "note": "https://dans-une-note.example"},
                {"reference_fr": "B", "sources": []},
                {"reference_fr": "C", "sources": ["https://a.example/1"]},
                {"reference_fr": "D"},
            ],
        }
        self.assertEqual(controle_sources.adresses(donnees),
                         ["https://a.example/1", "https://b.example/2"])

    def test_classement_des_reponses(self):
        self.assertEqual(controle_sources.classer(200, {}), "ok")
        self.assertEqual(controle_sources.classer(404, {}), "echec")
        self.assertEqual(controle_sources.classer(403, {}), "echec")
        self.assertEqual(controle_sources.classer("erreur : timeout", {}), "echec")
        # défis anti-robots identifiés par leur en-tête : ni succès ni échec
        self.assertEqual(controle_sources.classer(202, {"x-amzn-waf-action": "challenge"}), "defi")
        self.assertEqual(controle_sources.classer(403, {"cf-mitigated": "challenge"}), "defi")
        self.assertEqual(controle_sources.classer(202, {}), "echec")

    def test_glossaire_nl_sources_http(self):
        donnees = yaml.safe_load((ROOT / "data/nl/glossaire-traduction.yml").read_text(encoding="utf-8"))
        urls = controle_sources.adresses(donnees)
        self.assertTrue(urls)
        self.assertTrue(all(u.startswith("https://") for u in urls))


class TestValidationNl(unittest.TestCase):
    """make validate-nl sur l'arbre réel : BacASable retire les clauses nl, ce test les garde."""

    def test_arbre_reel_sans_erreur(self):
        _, erreurs, _ = validate.check("nl")
        self.assertEqual(erreurs, [])

    def test_chiffres_identiques_au_francais(self):
        self.assertEqual(controle_chiffres.ecarts("nl"), [])

    def test_clause_cassee_detectee(self):
        # même fonction sur une copie : une clause adaptée sans note d'adaptation est refusée
        with BacASable() as b:
            b.ecrire_en("COM-E-02", titre="Titel", lang="nl",
                        entete_sup="adaptation: true\nadaptation_pays: [BE]\nrelecture: a_faire\n")
            _, erreurs, _ = validate.check("nl")
        self.assertTrue(any("COM-E-02" in e for e in erreurs), erreurs)


if __name__ == "__main__":
    unittest.main()

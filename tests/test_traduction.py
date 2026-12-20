# -*- coding: utf-8 -*-
"""Tests de la traduction anglaise : chargeur, empreintes, états."""
import shutil
import sys
import tempfile
import unittest

import yaml
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import clausier  # noqa: E402
import traduction  # noqa: E402
import validate  # noqa: E402


class BacASable:
    """Copie de content/ et data/ dans un dossier temporaire, le temps d'un test."""

    def __enter__(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="clausier-trad-"))
        shutil.copytree(ROOT / "content", self.tmp / "content")
        shutil.copytree(ROOT / "data", self.tmp / "data")
        # état connu, indépendant de l'avancement de la traduction : aucun texte traduit
        for kind in ("clauses", "segments", "pages", "site"):
            shutil.rmtree(self.tmp / "content/en" / kind, ignore_errors=True)
        # autres langues : les clauses traduites sortent aussi du bac à sable
        for lang in ("nl", "de"):
            shutil.rmtree(self.tmp / "content" / lang / "clauses", ignore_errors=True)
        for f in (self.tmp / "data/en").glob("*.yml"):
            if "traduction" in (yaml.safe_load(f.read_text(encoding="utf-8")) or {}):
                f.unlink()
        self.anciens = clausier.CONTENT, clausier.DATA
        clausier.CONTENT, clausier.DATA = self.tmp / "content", self.tmp / "data"
        return self

    def __exit__(self, *exc):
        clausier.CONTENT, clausier.DATA = self.anciens
        shutil.rmtree(self.tmp, ignore_errors=True)

    def fr(self, ident):
        return next(clausier.CONTENT.joinpath("clauses").rglob(f"{ident}.md"))

    def ecrire_en(self, ident, titre="An English title", empreinte_ok=True, corps=None,
                  entete_sup="", lang="en"):
        """Clause traduite dans content/<lang>/ ; une langue sans data/<lang>/colonnes.yml
        reprend les rubriques anglaises (copiées de data/en/)."""
        if lang != "en" and not (clausier.DATA / lang / "colonnes.yml").exists():
            (clausier.DATA / lang).mkdir(exist_ok=True)
            shutil.copy2(clausier.DATA / "en/colonnes.yml", clausier.DATA / lang / "colonnes.yml")
        src = self.fr(ident)
        segment = src.parent.name
        sha = clausier.empreinte(src) if empreinte_ok else "0" * 64
        if corps is None:
            fr = clausier.parse_clause(src)
            en_titres = {r["titre"]: r for r in clausier.load_yaml("colonnes.yml")["rubriques"]}
            champs_en = {r["champ"]: r["titre"] for r in clausier.load_yaml("colonnes.yml", lang)["rubriques"]}
            corps = "".join(f"## {champs_en[en_titres[t]['champ']]}\n\nText.\n\n" for t, _ in fr.rubriques)
            corps += "".join(f"[^{n}]: Note.\n" for n in fr.notes)
            if fr.notes:
                corps = corps.replace("Text.", "Text" + "".join(f"[^{n}]" for n in fr.notes) + ".", 1)
        dest = clausier.CONTENT / lang / "clauses" / segment / f"{ident}.md"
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
            clausier.load_clauses(lang="it")
        with self.assertRaises(ValueError):
            clausier.load_page_lang("pages", "approche", "it")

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
        with BacASable():
            (clausier.DATA / "en/segments.yml").unlink(missing_ok=True)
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
            (clausier.DATA / "en/lexique.yml").unlink(missing_ok=True)   # indépendant de l'avancement
            self.assertEqual(clausier.etat_yaml("lexique.yml"), "non_traduite")
            sha = clausier.empreinte(clausier.DATA / "lexique.yml")
            (clausier.DATA / "en").mkdir(exist_ok=True)
            (clausier.DATA / "en/lexique.yml").write_text(
                f"traduction:\n  source_sha256: '{sha}'\n  date: '2026-12-08'\ntermes: []\n", encoding="utf-8")
            self.assertEqual(clausier.etat_yaml("lexique.yml"), "traduite")
            (clausier.DATA / "lexique.yml").write_text("termes: []\n", encoding="utf-8")
            self.assertEqual(clausier.etat_yaml("lexique.yml"), "perimee")


def erreurs_en():
    return validate.check("en")[1]


class TestJournalTraduit(unittest.TestCase):
    """Contenu réel : une clause traduite dont le français a un journal en porte la traduction."""

    def test_journaux_traduits(self):
        manquants = [c.id for c in clausier.load_clauses(lang="en")
                     if c.lang == "en" and c["modifications"] and not c["modifications_traduites"]]
        self.assertEqual(manquants, [])


class TestYamlTraduit(unittest.TestCase):
    """data/<lang>/x.yml ne porte que les textes traduits : il est fusionné sur le français."""

    def ecrire(self, name, texte):
        p = clausier.DATA / "en" / name
        p.write_text(f"traduction:\n  source_sha256: '{clausier.empreinte(clausier.DATA / name)}'\n"
                     f"  date: '2026-12-08'\n" + texte, encoding="utf-8")

    def test_fusion_sur_le_francais(self):
        with BacASable():
            self.ecrire("metadata.yml", "titre: Sustainable IT Procurement Clause Book\n"
                                        "licence_contenu:\n  mention: English notice.\n")
            m = clausier.load_yaml("metadata.yml", "en")
            fr = clausier.load_yaml("metadata.yml")
            self.assertEqual(m["titre"], "Sustainable IT Procurement Clause Book")
            self.assertEqual(m["licence_contenu"]["mention"], "English notice.")
            self.assertEqual(m["licence_contenu"]["court"], fr["licence_contenu"]["court"])
            self.assertEqual(m["matomo"], fr["matomo"])
            self.assertEqual(clausier.load_yaml("metadata.yml")["titre"], fr["titre"])

    def test_segments_structure_differente_refusee(self):
        with BacASable():
            import yaml
            segs = clausier.load_yaml("segments.yml")
            segs["segments"][0]["sections"][0]["prefixe"] = "XXX-Q"
            self.ecrire("segments.yml", yaml.safe_dump({k: v for k, v in segs.items()}, allow_unicode=True))
            _, erreurs, _ = validate.check("en")
            self.assertTrue(any("segments.yml" in e and "prefixe" in e for e in erreurs), erreurs)

    def test_references_adresse_modifiee_refusee(self):
        with BacASable():
            import yaml
            refs = clausier.load_yaml("references.yml")
            refs["references"][0]["url"] = "https://example.org/"
            self.ecrire("references.yml", yaml.safe_dump(refs, allow_unicode=True))
            _, erreurs, _ = validate.check("en")
            self.assertTrue(any("references.yml" in e and "url" in e for e in erreurs), erreurs)

    def test_lexique_nombre_de_termes_refuse(self):
        with BacASable():
            import yaml
            lex = clausier.load_yaml("lexique.yml")
            lex["termes"] = lex["termes"][1:]
            self.ecrire("lexique.yml", yaml.safe_dump(lex, allow_unicode=True))
            _, erreurs, _ = validate.check("en")
            self.assertTrue(any("lexique.yml" in e for e in erreurs), erreurs)

    def test_champ_manquant_dans_une_liste_refuse(self):
        with BacASable():
            import yaml
            lex = clausier.load_yaml("lexique.yml")
            del lex["termes"][0]["categorie"]
            segs = clausier.load_yaml("segments.yml")
            segs["segments"][0]["sections"][0]["titre_source"] = None
            self.ecrire("lexique.yml", yaml.safe_dump(lex, allow_unicode=True))
            self.ecrire("segments.yml", yaml.safe_dump(segs, allow_unicode=True))
            _, erreurs, _ = validate.check("en")
            self.assertTrue(any("lexique.yml" in e and "categorie" in e for e in erreurs), erreurs)
            self.assertTrue(any("segments.yml" in e and "titre_source" in e for e in erreurs), erreurs)

    def test_metadata_configuration_non_traduisible(self):
        with BacASable():
            self.ecrire("metadata.yml", "titre: T\nmatomo:\n  site_id: 99\nlicence_contenu: null\n")
            _, erreurs, _ = validate.check("en")
            self.assertTrue(any("metadata.yml" in e and "matomo" in e for e in erreurs), erreurs)
            self.assertTrue(any("metadata.yml" in e and "licence_contenu" in e for e in erreurs), erreurs)

    def test_yaml_mal_forme_signale_sans_plantage(self):
        with BacASable():
            (clausier.DATA / "en/lexique.yml").write_text("termes: [\n  - :", encoding="utf-8")
            _, erreurs, _ = validate.check("en")
            self.assertTrue(any("lexique.yml" in e for e in erreurs), erreurs)

    def test_yaml_vide_ne_masque_pas_le_francais(self):
        with BacASable():
            (clausier.DATA / "en/references.yml").write_text("", encoding="utf-8")
            self.assertEqual(clausier.load_yaml("references.yml", "en"), clausier.load_yaml("references.yml"))

    def test_yaml_traduit_conforme_accepte(self):
        with BacASable():
            import yaml
            self.ecrire("references.yml", yaml.safe_dump(clausier.load_yaml("references.yml"), allow_unicode=True))
            _, erreurs, _ = validate.check("en")
            self.assertEqual([e for e in erreurs if "references.yml" in e], [])


class TestValidationEn(unittest.TestCase):
    def test_non_traduite_pas_une_erreur(self):
        with BacASable():
            self.assertEqual(erreurs_en(), [])

    def test_traduction_correcte_acceptee(self):
        with BacASable() as b:
            b.ecrire_en("COM-E-01")
            b.ecrire_en("CLD-Q-01")
            self.assertEqual(erreurs_en(), [])

    def test_orphelin_refuse(self):
        with BacASable() as b:
            dest = b.ecrire_en("COM-E-01")
            dest.rename(dest.with_name("COM-E-99.md"))
            dest.with_name("COM-E-99.md").write_text(
                dest.with_name("COM-E-99.md").read_text(encoding="utf-8").replace("id: COM-E-01", "id: COM-E-99"),
                encoding="utf-8")
            self.assertTrue(any("COM-E-99" in e and "sans clause française" in e for e in erreurs_en()))

    def test_rubriques_desalignees_refusees(self):
        with BacASable() as b:
            b.ecrire_en("COM-E-01", corps="## Deliverables\n\nText.\n")
            self.assertTrue(any("COM-E-01" in e and "rubriques" in e for e in erreurs_en()))

    def test_rubrique_anglaise_inconnue_refusee(self):
        with BacASable() as b:
            dest = b.ecrire_en("COM-E-01")
            dest.write_text(dest.read_text(encoding="utf-8").replace("## Deliverables", "## Livrables"),
                            encoding="utf-8")
            self.assertTrue(any("rubrique non autorisée" in e and "Livrables" in e for e in erreurs_en()))

    def test_adaptation_sans_note_refusee(self):
        with BacASable() as b:
            b.ecrire_en("COM-E-01", entete_sup="adaptation: true\n")
            self.assertTrue(any("Adaptation note" in e for e in erreurs_en()))

    def test_note_sans_adaptation_refusee(self):
        with BacASable() as b:
            dest = b.ecrire_en("COM-E-01")
            dest.write_text(dest.read_text(encoding="utf-8") + "\n## Adaptation note\n\nWhy: https://example.org/source\n",
                            encoding="utf-8")
            self.assertTrue(any("adaptation: true" in e for e in erreurs_en()))

    def test_adaptation_avec_note_acceptee(self):
        with BacASable() as b:
            dest = b.ecrire_en("COM-E-01", entete_sup="adaptation: true\n")
            dest.write_text(dest.read_text(encoding="utf-8") + "\n## Adaptation note\n\nWhy: https://example.org/source\n",
                            encoding="utf-8")
            self.assertEqual(erreurs_en(), [])

    def test_notes_differentes_refusees(self):
        with BacASable() as b:
            avec_note = next(c for c in clausier.load_clauses() if c.notes)
            b.ecrire_en(avec_note.id, corps="".join(
                f"## {t}\n\nText.\n\n" for t in _titres_en(avec_note)))
            self.assertTrue(any(avec_note.id in e and "appels de note" in e for e in erreurs_en()))

    def test_note_adaptation_sans_source_refusee(self):
        """Une note d'adaptation cite au moins une source (URL officielle)."""
        with BacASable() as b:
            dest = b.ecrire_en("COM-E-01", entete_sup="adaptation: true\n")
            dest.write_text(dest.read_text(encoding="utf-8") + "\n## Adaptation note\n\nWhy, without a source.\n",
                            encoding="utf-8")
            self.assertTrue(any("COM-E-01" in e and "source" in e for e in erreurs_en()))

    def test_liste_collee_au_paragraphe_refusee(self):
        """Sans ligne vide avant une liste, Python-Markdown affiche les puces en texte."""
        with BacASable() as b:
            dest = b.ecrire_en("COM-E-01")
            t = dest.read_text(encoding="utf-8")
            dest.write_text(t.replace("## Deliverables\n\n", "## Deliverables\n\nIntro:\n- item\n\n", 1),
                            encoding="utf-8")
            self.assertTrue(any("COM-E-01" in e and "ligne vide" in e for e in erreurs_en()))

    def test_journal_traduit_doit_suivre_le_francais(self):
        """Les dates du journal anglais reprennent celles du français, dans le même ordre."""
        with BacASable() as b:
            b.ecrire_en("COM-E-01", entete_sup="modifications:\n  - {date: '2026-12-08', description: Fixed.}\n")
            self.assertTrue(any("COM-E-01" in e and "modifications" in e for e in erreurs_en()))

    def test_continuation_d_element_de_liste_acceptee(self):
        """Une ligne indentée qui prolonge un élément de liste n'est pas un paragraphe."""
        with BacASable() as b:
            dest = b.ecrire_en("COM-E-01")
            t = dest.read_text(encoding="utf-8")
            dest.write_text(t.replace("## Deliverables\n\n", "## Deliverables\n\n- item one\n  continued\n- item two\n\n", 1),
                            encoding="utf-8")
            self.assertFalse(any("COM-E-01" in e and "ligne vide" in e for e in erreurs_en()))

    def test_note_adaptation_doit_etre_en_dernier(self):
        with BacASable() as b:
            dest = b.ecrire_en("COM-E-01", entete_sup="adaptation: true\n")
            t = dest.read_text(encoding="utf-8")
            dest.write_text(t.replace("## Deliverables", "## Adaptation note\n\nWhy: https://example.org/source\n\n## Deliverables"),
                            encoding="utf-8")
            self.assertTrue(any("en dernier" in e for e in erreurs_en()))

    def test_fichiers_illisibles_signales_sans_plantage(self):
        with BacASable() as b:
            b.ecrire_en("COM-E-01")
            b.fr("COM-E-01").write_text("pas d'en-tête\n", encoding="utf-8")
            page = clausier.CONTENT / "en/pages/approche.md"
            page.parent.mkdir(parents=True)
            page.write_text("sans en-tête\n", encoding="utf-8")
            errs = erreurs_en()
            self.assertTrue(any("COM-E-01" in e for e in errs))
            self.assertTrue(any("approche" in e for e in errs))

    def test_entete_sans_empreinte_refuse(self):
        with BacASable() as b:
            dest = b.ecrire_en("COM-E-01")
            dest.write_text(dest.read_text(encoding="utf-8").replace("  source_sha256:", "  sha:"),
                            encoding="utf-8")
            self.assertTrue(any("COM-E-01" in e and "en-tête" in e for e in erreurs_en()))

    def test_perimee_avertissement_pas_erreur(self):
        with BacASable() as b:
            b.ecrire_en("COM-E-01", empreinte_ok=False)
            _, erreurs, avert = validate.check("en")
            self.assertEqual(erreurs, [])
            self.assertTrue(any("COM-E-01" in w and "périmée" in w for w in avert))

    def test_page_anglaise_sans_source_refusee(self):
        with BacASable():
            dest = clausier.CONTENT / "en/pages/inexistante.md"
            dest.parent.mkdir(parents=True)
            dest.write_text("---\ntraduction:\n  source_sha256: 'x'\n  date: '2026-12-08'\n---\n\nText.\n",
                            encoding="utf-8")
            self.assertTrue(any("inexistante" in e for e in erreurs_en()))

    def test_anglais_reel_valide(self):
        """Les textes anglais réels du dépôt (hors bac à sable) passent la validation."""
        self.assertEqual(validate.check("en")[1], [])

    def test_francais_toujours_valide(self):
        self.assertEqual(validate.check()[1], [])


def _titres_en(fr):
    en_par_champ = {r["champ"]: r["titre"] for r in clausier.load_yaml("colonnes.yml", "en")["rubriques"]}
    fr_champ = {r["titre"]: r["champ"] for r in clausier.load_yaml("colonnes.yml")["rubriques"]}
    return [en_par_champ[fr_champ[t]] for t, _ in fr.rubriques]


class TestOutilTraduction(unittest.TestCase):
    def test_etat_vide(self):
        with BacASable():
            (clausier.DATA / "en/lexique.yml").unlink(missing_ok=True)   # indépendant de l'avancement
            e = traduction.etat()
            self.assertEqual(e["couverture"], "0/102")
            self.assertEqual(len([m for m in e["manquantes"] if "/" not in m]), 102)
            self.assertIn("pages/approche", e["manquantes"])
            self.assertIn("data/lexique.yml", e["manquantes"])
            self.assertFalse(traduction.complete())

    def test_etat_liste_perimee_et_adaptee(self):
        with BacASable() as b:
            b.ecrire_en("COM-E-01", empreinte_ok=False)
            dest = b.ecrire_en("CLD-Q-01", entete_sup="adaptation: true\n")
            dest.write_text(dest.read_text(encoding="utf-8") + "\n## Adaptation note\n\nWhy: https://example.org/source\n",
                            encoding="utf-8")
            e = traduction.etat()
            self.assertEqual(e["perimees"], ["COM-E-01"])
            self.assertEqual(e["adaptees"], ["CLD-Q-01"])
            self.assertEqual(e["couverture"], "2/102")

    def test_empreinte_remet_a_jour_clause(self):
        with BacASable() as b:
            b.ecrire_en("COM-E-01", empreinte_ok=False)
            traduction.mettre_a_jour("COM-E-01")
            self.assertEqual(traduction.etat()["perimees"], [])

    def test_empreinte_remet_a_jour_page_et_yaml(self):
        with BacASable():
            page = clausier.CONTENT / "en/pages/approche.md"
            page.parent.mkdir(parents=True)
            page.write_text("---\ntraduction:\n  source_sha256: 'x'\n  date: '2026-12-08'\n---\n\nA.\n",
                            encoding="utf-8")
            (clausier.DATA / "en/lexique.yml").write_text(
                "traduction:\n  source_sha256: 'x'\n  date: '2026-12-08'\ntermes: []\n", encoding="utf-8")
            self.assertIn("pages/approche", traduction.etat()["perimees"])
            traduction.mettre_a_jour("pages/approche")
            traduction.mettre_a_jour("data/lexique.yml")
            e = traduction.etat()
            self.assertNotIn("pages/approche", e["perimees"])
            self.assertNotIn("data/lexique.yml", e["perimees"])

    def test_empreinte_ne_touche_que_le_bloc_traduction(self):
        with BacASable():
            yml = clausier.DATA / "en/references.yml"
            yml.write_text("references:\n  - id: a\n    date: '2001-01-01'\n    note: 'source_sha256: z'\n"
                           "traduction:\n  source_sha256: 'x'\n  date: '2020-01-01'\n", encoding="utf-8")
            traduction.mettre_a_jour("data/references.yml")
            texte = yml.read_text(encoding="utf-8")
            self.assertIn("    date: '2001-01-01'", texte)
            self.assertIn("note: 'source_sha256: z'", texte)
            self.assertIn(f"  source_sha256: '{clausier.empreinte(clausier.DATA / 'references.yml')}'", texte)
            self.assertNotIn("2020-01-01", texte)
            self.assertEqual(clausier.etat_yaml("references.yml"), "traduite")

    def test_empreinte_sans_bloc_refusee(self):
        with BacASable():
            page = clausier.CONTENT / "en/pages/approche.md"
            page.parent.mkdir(parents=True)
            page.write_text("---\ntitre: x\n---\n\nsource_sha256: y\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                traduction.mettre_a_jour("pages/approche")
            self.assertIn("source_sha256: y", page.read_text(encoding="utf-8"))

    def test_couverture_ignore_clause_non_publiee(self):
        with BacASable() as b:
            b.ecrire_en("COM-E-01")
            src = b.fr("COM-E-01")
            src.write_text(src.read_text(encoding="utf-8").replace("statut: validee", "statut: archivee"),
                           encoding="utf-8")
            self.assertEqual(traduction.etat()["couverture"], "0/101")
            self.assertEqual(validate.couverture("en"), "0/101")

    def test_empreinte_cible_inconnue(self):
        with BacASable():
            with self.assertRaises(ValueError):
                traduction.mettre_a_jour("COM-E-01")   # pas de fichier anglais

    def test_rapport_ecrit(self):
        with BacASable():
            out = clausier.CONTENT.parent / "rapport.md"
            traduction.ecrire_rapport(out)
            texte = out.read_text(encoding="utf-8")
            self.assertIn("0/102", texte)
            self.assertIn("COM-E-01", texte)


if __name__ == "__main__":
    unittest.main()

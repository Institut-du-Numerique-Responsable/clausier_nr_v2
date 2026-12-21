# -*- coding: utf-8 -*-
"""Tests de la chaîne multilingue : langues du site, pays, bandeau « travaux en cours »."""
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(Path(__file__).parent))
import clausier  # noqa: E402
import validate  # noqa: E402
import build_site  # noqa: E402
import retours  # noqa: E402
import build_excel  # noqa: E402
import build_pdf  # noqa: E402
import references  # noqa: E402
import traduction  # noqa: E402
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
        self.assertEqual(clausier.langues_site(), ("fr", "en", "nl"))

    def test_langue_site_sans_i18n(self):
        with BacASable():
            ecrire_langues(site=["fr", "en", "de"])
            with self.assertRaisesRegex(ValueError, "i18n/de.yml"):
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


NOTE = "## Aanpassingsnota\n\n{texte}\n\nSource : https://www.ejustice.just.fgov.be/\n"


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

    def test_en_refuse_champs_pays(self):
        # l'anglais n'a pas d'adaptation nationale : la génération ne saurait pas les afficher
        with BacASable() as bac:
            dest = bac.ecrire_en("COM-E-03", entete_sup="adaptation: true\nrelecture: a_faire\n")
            dest.write_text(dest.read_text(encoding="utf-8") + NOTE.replace("Aanpassingsnota", "Adaptation note").format(texte="Text."), encoding="utf-8")
            err = validate.check("en")[1]
        self.assertTrue(any("relecture" in m for m in err), err)

    def test_nl_pays_sans_adaptation(self):
        with BacASable() as bac:
            bac.ecrire_en("COM-E-03", titre="Een titel", lang="nl", entete_sup="adaptation_pays: [BE]\n")
            err = validate.check("nl")[1]
        self.assertTrue(any("adaptation_pays" in m for m in err), err)

    def test_en_inchange(self):
        self.assertEqual(validate.check("en")[1], [])


def langue_fictive_nl():
    """Dans le bac à sable : data/i18n/nl.yml copié de l'anglais, nl publié sur le site."""
    i18n = yaml.safe_load((clausier.DATA / "i18n/en.yml").read_text(encoding="utf-8"))
    i18n.update(lang="nl", og_locale="nl_BE", nom_langue="Nederlands")
    i18n["llms"]["renvoi"] = "Nederlandse versie: {b}nl/llms.txt"
    i18n["bandeau"].update(travaux="Deze versie is in ontwikkeling. {lien}", retour="Laat het ons weten",
                           relecture="Aanpassing nog niet nagelezen.")
    i18n["retours"] = {"sujet": "[Clausier {code}] {page}", "corps": "Pagina: {url}"}
    i18n["pdf"]["fichier"] = "clausulebundel-v2.pdf"
    (clausier.DATA / "i18n/nl.yml").write_text(yaml.safe_dump(i18n, allow_unicode=True), encoding="utf-8")
    ecrire_langues(site=["fr", "en", "nl"])


class TestSiteTroisLangues(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bac = BacASable().__enter__()
        cls.tmp = Path(tempfile.mkdtemp(prefix="clausier-site-nl-"))
        try:
            langue_fictive_nl()
            # une référence sans titre_nl : le site nl retombe sur son titre anglais
            fichier = clausier.DATA / "references-citees.yml"
            refs = yaml.safe_load(fichier.read_text(encoding="utf-8"))
            cls.sans_nl = refs["references"][0]
            cls.fichier_refs = references.FICHIER   # references.py lit data/ hors bac à sable
            references.FICHIER = fichier
            fichier.write_text(re.sub(r'^    titre_nl: .*\n', "", fichier.read_text(encoding="utf-8"),
                                      count=1, flags=re.M), encoding="utf-8")
            cls.bac.ecrire_en("COM-E-01", titre="The CONTRACTOR must have a CSR approach")
            cls.bac.ecrire_en("COM-E-02", titre="A second clause")
            cls.bac.ecrire_en("COM-E-01", titre="De OPDRACHTNEMER heeft een MVO-aanpak", lang="nl")
            for ident, etat in (("COM-E-03", "a_faire"), ("COM-E-04", "relue")):
                dest = cls.bac.ecrire_en(ident, titre="Aangepast", lang="nl",
                                         entete_sup=f"adaptation: true\nadaptation_pays: [BE]\nrelecture: {etat}\n")
                dest.write_text(dest.read_text(encoding="utf-8") + NOTE.format(texte="### België\n\nTekst."),
                                encoding="utf-8")
            cls.site = cls.tmp / "site"
            build_site.build_all(cls.site)
        except Exception:   # sans tearDownClass, le bac à sable resterait actif
            cls.tearDownClass()
            raise

    @classmethod
    def tearDownClass(cls):
        if hasattr(cls, "fichier_refs"):
            references.FICHIER = cls.fichier_refs
        cls.bac.__exit__(None, None, None)
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def lire(self, rel):
        return (self.site / rel).read_text(encoding="utf-8")

    def test_dossier_nl(self):
        self.assertTrue((self.site / "nl/clausier/clauses/COM-E-01/index.html").exists())
        self.assertIn('<html lang="nl">', self.lire("nl/clausier/clauses/COM-E-01/index.html"))

    def test_selecteur_trois_langues(self):
        h = self.lire("clausier/clauses/COM-E-01/index.html")
        liens = re.findall(r'<a class="bascule" href="([^"]+)" hreflang="(\w+)" lang="\w+">([^<]+)</a>', h)
        self.assertEqual([(lg, nom) for _, lg, nom in liens], [("en", "English"), ("nl", "Nederlands")])
        self.assertTrue(liens[0][0].endswith("en/clausier/clauses/COM-E-01/"), liens)
        self.assertTrue(liens[1][0].endswith("nl/clausier/clauses/COM-E-01/"), liens)
        h_nl = self.lire("nl/clausier/clauses/COM-E-01/index.html")
        self.assertEqual(re.findall(r'class="bascule"[^>]*>([^<]+)<', h_nl), ["Français", "English"])

    def test_selecteur_ordre_fixe(self):
        """Le sélecteur garde le même ordre sur toutes les pages : la langue courante reste
        à sa place, sans lien, au lieu de disparaître et de décaler les autres."""
        motif = r'<(a|span) class="bascule[^"]*"[^>]*lang="(\w+)"[^>]*>([^<]+)</\1>'
        for rel, courante in [("clausier/clauses/COM-E-01/index.html", "fr"),
                              ("en/clausier/clauses/COM-E-01/index.html", "en"),
                              ("nl/clausier/clauses/COM-E-01/index.html", "nl")]:
            elems = re.findall(motif, self.lire(rel))
            self.assertEqual([lg for _, lg, _ in elems], ["fr", "en", "nl"], rel)
            self.assertEqual([lg for tag, lg, _ in elems if tag == "span"], [courante], rel)
        self.assertIn('<span class="bascule courante" aria-current="true" lang="nl">Nederlands</span>',
                      self.lire("nl/clausier/clauses/COM-E-01/index.html"))

    def test_hreflang_trois_langues(self):
        h = self.lire("clausier/clauses/COM-E-01/index.html")
        self.assertEqual(re.findall(r'hreflang="([\w-]+)" href=', h), ["fr", "en", "nl", "x-default"])

    def test_hreflang_exclut_langue_noindex(self):
        for rel in ("clausier/clauses/COM-E-02/index.html", "en/clausier/clauses/COM-E-02/index.html"):
            h = self.lire(rel)
            self.assertEqual(re.findall(r'hreflang="([\w-]+)" href=', h), ["fr", "en", "x-default"], rel)
        self.assertIn('content="noindex"', self.lire("nl/clausier/clauses/COM-E-02/index.html"))

    def test_llms_renvoie_aux_autres_langues(self):
        idx = self.lire("llms.txt")
        self.assertIn("en/llms.txt", idx)
        self.assertIn("nl/llms.txt", idx)

    def test_reference_titre_repli(self):
        titre_en = self.sans_nl["titre_en"]
        self.assertIn(titre_en.replace("&", "&amp;").replace("'", "&#x27;").replace('"', "&quot;"),
                      self.lire("nl/references/index.html"))

    def test_sitemap_nl(self):
        self.assertIn("nl/clausier/clauses/COM-E-01/", self.lire("sitemap.xml"))
        self.assertNotIn("nl/clausier/clauses/COM-E-02/", self.lire("sitemap.xml"))

    def test_bandeau_travaux_nl(self):
        h = self.lire("nl/clausier/clauses/COM-E-01/index.html")
        self.assertIn('class="travaux"', h)
        self.assertIn('href="mailto:contact@institutnr.org?subject=%5BClausier%20NL%5D%20COM-E-01', h)

    def test_pas_de_bandeau_travaux_en_fr(self):
        for p in list((self.site / "en").rglob("*.html"))[:40] + [self.site / "index.html"]:
            self.assertNotIn('class="travaux"', p.read_text(encoding="utf-8"), p)

    def test_relecture_a_faire(self):
        self.assertIn('class="relecture', self.lire("nl/clausier/clauses/COM-E-03/index.html"))
        self.assertNotIn('class="relecture', self.lire("nl/clausier/clauses/COM-E-04/index.html"))


class TestCles(unittest.TestCase):
    def test_cle_i18n_manquante_nommee(self):
        with BacASable():
            langue_fictive_nl()
            f = clausier.DATA / "i18n/nl.yml"
            i18n = yaml.safe_load(f.read_text(encoding="utf-8"))
            del i18n["nom_langue"]
            del i18n["retours"]
            f.write_text(yaml.safe_dump(i18n, allow_unicode=True), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, r"data/i18n/nl\.yml.*nom_langue.*retours"):
                clausier.langues_site()


class TestBandeauDesactive(unittest.TestCase):
    def test_bandeau_absent_si_false(self):
        tmp = Path(tempfile.mkdtemp(prefix="clausier-site-nl-"))
        try:
            with BacASable():
                langue_fictive_nl()
                ecrire_langues(bandeau_travaux={"nl": False})
                build_site.build_all(tmp / "site")
                h = (tmp / "site/nl/index.html").read_text(encoding="utf-8")
                self.assertNotIn('class="travaux"', h)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


class TestMailtoTitre(unittest.TestCase):
    def test_sujet_avec_titre(self):
        from urllib.parse import parse_qs, urlsplit
        i18n = {"retours": {"sujet": "[Clausier {code}] {page} – {titre}", "corps": "Pagina: {url}\nLand: "}}
        q = parse_qs(urlsplit(retours.mailto("c@x", "nl", "COM-E-01", "https://x/", i18n, titre="MVO")).query)
        self.assertEqual(q["subject"], ["[Clausier NL] COM-E-01 – MVO"])
        self.assertEqual(q["body"], ["Pagina: https://x/\nLand: "])


class TestMailto(unittest.TestCase):
    I18N = {"retours": {"sujet": "[Clausier {code}] {page}", "corps": "Pagina: {url}"}}

    def test_mailto_encode(self):
        from urllib.parse import parse_qs, urlsplit
        m = retours.mailto("contact@institutnr.org", "nl", "Accès & données", "https://x/nl/?a=1&b=2", self.I18N)
        u = urlsplit(m)
        self.assertEqual((u.scheme, u.path), ("mailto", "contact@institutnr.org"))
        self.assertNotIn(" ", m)
        q = parse_qs(u.query)
        self.assertEqual(q["subject"], ["[Clausier NL] Accès & données"])
        self.assertEqual(q["body"], ["Pagina: https://x/nl/?a=1&b=2"])


class TestLivrablesNl(unittest.TestCase):
    """Classeur et PDF d'une langue fictive nl (bac à sable), générés en mode essai (force)."""

    def test_pdf_sortie_en(self):
        self.assertEqual(build_pdf.sortie("en").name, "sustainable-it-procurement-clause-book-v2.pdf")

    def test_pdf_nl_bandeau(self):
        with BacASable() as bac:
            langue_fictive_nl()
            bac.ecrire_en("COM-E-01", titre="Een titel", lang="nl")
            h = build_pdf.document("nl", force=True)
        self.assertIn('lang="nl"', h)
        self.assertIn("Deze versie is in ontwikkeling.", h)
        self.assertIn('href="mailto:contact@institutnr.org"', h)

    def test_pdf_nl_relecture(self):
        with BacASable() as bac:
            langue_fictive_nl()
            dest = bac.ecrire_en("COM-E-03", titre="Aangepast", lang="nl",
                                 entete_sup="adaptation: true\nadaptation_pays: [BE]\nrelecture: a_faire\n")
            dest.write_text(dest.read_text(encoding="utf-8") + NOTE.format(texte="### België\n\nTekst."),
                            encoding="utf-8")
            h = build_pdf.document("nl", force=True)
        self.assertEqual(h.count('class="relecture"'), 1)
        self.assertIn("Aanpassing nog niet nagelezen.", h)

    def test_pdf_en_sans_bandeau(self):
        self.assertNotIn('class="travaux"', build_pdf.document("en", force=True))

    def test_excel_nl_bandeau(self):
        from openpyxl import load_workbook
        tmp = Path(tempfile.mkdtemp(prefix="clausier-xlsx-nl-"))
        try:
            with BacASable() as bac:
                langue_fictive_nl()
                bac.ecrire_en("COM-E-01", titre="Een titel", lang="nl")
                build_excel.build(tmp / "nl.xlsx", lang="nl", force=True)
            ws = load_workbook(tmp / "nl.xlsx").worksheets[0]
            self.assertEqual(ws["A2"].value, "Deze versie is in ontwikkeling. contact@institutnr.org")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


class TestOutils(unittest.TestCase):
    def test_references_langue_nl(self):
        with BacASable() as bac:
            dest = bac.ecrire_en("COM-E-01", titre="Een titel", lang="nl")
            dest.write_text(dest.read_text(encoding="utf-8").replace(
                "Text.", "Zie https://www.ejustice.just.fgov.be/eli/wet/2016/06/17/2016021053.", 1), encoding="utf-8")
            references._lire.cache_clear()
            try:
                cites = references.liens_cites()
            finally:
                references._lire.cache_clear()
        url = "https://www.ejustice.just.fgov.be/eli/wet/2016/06/17/2016021053"
        self.assertEqual(cites.get(url), {("nl", "COM-E-01")})

    def test_rapport_par_langue(self):
        self.assertEqual(traduction.rapport("en").name, "rapport-traduction.md")
        self.assertEqual(traduction.rapport("nl").name, "rapport-traduction-nl.md")


if __name__ == "__main__":
    unittest.main()

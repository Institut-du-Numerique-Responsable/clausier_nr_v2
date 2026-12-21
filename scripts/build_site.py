# -*- coding: utf-8 -*-
"""Génère le site statique dans dist/site/ à partir du Markdown.

Choix : un générateur Python d'environ 400 lignes plutôt qu'Astro ou un autre outil
Node. Le projet a déjà besoin de Python (validation, Excel) ; un seul outillage, deux
dépendances (PyYAML, Markdown), aucun node_modules. Voir docs/architecture.md.

Toutes les adresses sont relatives : le site fonctionne à la racine d'un domaine comme
dans un sous-dossier, et en ouvrant les fichiers en local.

Langues : le français à la racine, l'anglais dans en/ (même arborescence). Une page
anglaise dont le texte n'est pas encore traduit affiche le français, marqué lang="fr",
avec un bandeau. sitemap.xml et robots.txt couvrent les deux langues.

Usage : python scripts/build_site.py [--out dist/site]
"""
import argparse
import hashlib
import html
import json
import re
import shutil
import sys
from pathlib import Path

import markdown

sys.path.insert(0, str(Path(__file__).parent))
import clausier  # noqa: E402
import retours  # noqa: E402

ROOT = clausier.ROOT
ASSETS = ROOT / "site/assets"
EXCEL = ROOT / "dist/excel/Clausier-Numerique-Responsable-V2.xlsx"
PDF_V2 = ROOT / "sources/originaux/clausier-numerique-responsable-v2.pdf"
GRAVITE = {"fr": 0, "traduite": 0, "perimee": 1, "non_traduite": 2}

esc = html.escape


def prefixe(lang):
    """Dossier d'une langue dans le site : le français à la racine, les autres dans <lang>/."""
    return "" if lang == "fr" else f"{lang}/"


def resume(texte, limite):
    """Texte brut ramené à limite caractères, coupé à un mot, avec « … »."""
    texte = re.sub(r"\s+", " ", re.sub(r"\[[^\]]*\]", "", texte)).strip(" •")
    if len(texte) <= limite:
        return texte
    return texte[:limite - 1].rsplit(" ", 1)[0].rstrip(" ,;:.") + "…"


def journal_html(fr, traduit, lang):
    """Éléments <li> du journal des modifications d'une fiche.

    Sur une page traduite : la traduction du journal si la clause anglaise la porte, sinon le
    texte français marqué lang="fr" (lecteurs d'écran)."""
    if lang != "fr" and traduit:
        return "".join(f"<li>{esc(m['date'])}: {esc(m['description'])}</li>" for m in traduit)
    attr = ' lang="fr"' if lang != "fr" else ""
    return "".join(f"<li{attr}>{esc(m['date'])} : {esc(m['description'])}</li>" for m in fr or [])


def md(text):
    return markdown.markdown(text, extensions=["footnotes", "sane_lists"],
                             extension_configs={"footnotes": {"BACKLINK_TEXT": "↩"}})


def pire(*etats):
    """État de traduction d'une page faite de plusieurs textes : le plus en retard."""
    return max(etats, key=GRAVITE.get)


def i18n_js():
    """Contenu de assets/i18n.js : messages de clausier.js pour chaque langue."""
    msgs = {lang: clausier.load_yaml(f"i18n/{lang}.yml").get("js", {}) for lang in clausier.langues_site()}
    msgs = {lang: m for lang, m in msgs.items() if m}
    return ("/* Généré par scripts/build_site.py depuis data/i18n/ : ne pas modifier. */\n"
            "window.CLAUSIER_I18N = " + json.dumps(msgs, ensure_ascii=False, sort_keys=True) + ";\n")


class Site:
    def __init__(self, out, lang="fr"):
        self.out = out
        self.lang = lang
        self.i18n = clausier.load_yaml(f"i18n/{lang}.yml")
        self.prefixe = prefixe(lang)
        self.langues = clausier.langues_site()   # lu une fois : relu à chaque page, il coûte
        self.travaux = clausier.bandeau_travaux(lang)
        self.autres = [lg for lg in self.langues if lg != lang]   # langues du sélecteur
        self.noms_langues = {lg: clausier.load_yaml(f"i18n/{lg}.yml")["nom_langue"] for lg in self.langues}
        # Contenu dupliqué : une page traduite en repli français n'est pas indexée (noindex,
        # hors sitemap, sans hreflang). noindex : ses chemins ; noindex_autres : chemins noindex
        # des autres langues, exclus des hreflang (rempli par build_all).
        self.noindex, self.noindex_autres = set(), {}
        self.dates = {}   # chemin relatif -> date ISO de mise à jour (sitemap)
        self.titres = {}  # chemin relatif -> titre de la page (plan du site)
        self.meta = clausier.load_yaml("metadata.yml", lang)
        self.segs = clausier.load_yaml("segments.yml", lang)
        self.seg_by = {s["slug"]: s for s in self.segs["segments"]}
        self.sections = {sec["numero"]: (s, sec) for s in self.segs["segments"] for sec in s["sections"]}
        self.clauses = clausier.published(clausier.load_clauses(lang=lang))
        # titres de rubriques -> champ, français compris (clause servie en repli français)
        self.champ_de = {r["titre"]: r["champ"] for lg in dict.fromkeys(("fr", lang))
                         for r in clausier.load_yaml("colonnes.yml", lg)["rubriques"]}
        # empreinte des ressources : l'hébergeur les met en cache 7 jours
        h = hashlib.sha256()
        for f in sorted(ASSETS.iterdir()):
            h.update(f.read_bytes())
        h.update(i18n_js().encode("utf-8"))
        self.version_assets = h.hexdigest()[:10]
        titres = [c["titre"] for c in self.clauses]
        self.partage = {t for t in titres if titres.count(t) > 1}

    # ------------------------------------------------------------ outils
    def t(self, cle, **valeurs):
        """Libellé de data/i18n/<lang>.yml (clé pointée), gabarit rempli avec valeurs."""
        v = self.i18n
        for part in cle.split("."):
            v = v[part]
        return v.format_map(valeurs) if valeurs else v

    def taille(self, path):
        n = path.stat().st_size
        u = self.i18n["unites"]
        if n > 1_000_000:
            return u["mo"].format(n=f"{n / 1_000_000:.1f}".replace(".", u["decimale"]))
        return u["ko"].format(n=round(n / 1000))

    def en_francais(self, etat):
        """Vrai si le texte servi sur une page anglaise est le français (repli)."""
        return self.lang != "fr" and etat == "non_traduite"

    def bloc(self, etat, contenu, balise="div", attrs=""):
        """Enveloppe un texte ; lang="fr" quand il est servi en français sur une page traduite."""
        if balise == "div" and not attrs and not self.en_francais(etat):
            return contenu
        lang = ' lang="fr"' if self.en_francais(etat) else ""
        return f"<{balise}{attrs}{lang}>{contenu}</{balise}>"

    def urls(self, rel, ra):
        """(adresse de cette page, {langue: adresse de la page équivalente} des autres langues)."""
        if rel == "404.html":
            return f"/{self.prefixe}404.html", {lg: "/" + prefixe(lg) for lg in self.autres}
        return ra + self.prefixe + rel, {lg: ra + prefixe(lg) + rel for lg in self.autres}

    def sous(self, c):
        return {s["slug"]: s["libelle"] for s in self.seg_by[c["segment"]]["sous_segments"]}.get(
            c["sous_segment"], "")

    def precision(self, c):
        """Précision affichée quand l'intitulé est partagé (cellule fusionnée du V2)."""
        if c["titre"] not in self.partage:
            return ""
        com = clausier.md_to_plain(c.par_champ.get("commentaire", ""))
        return com if com and len(com) <= 70 else ""

    def phase(self, c):
        return self.segs["phases"][c["phase"]]["libelle"]

    def head_seo(self, rel, titre, desc, jsonld, etat="fr"):
        """URL canonique, OpenGraph et JSON-LD : adresses absolues, si l'URL du site est connue."""
        base = self.meta["liens"]["site"]
        out = []
        if self.en_francais(etat):
            out.append('<meta name="robots" content="noindex">')
            self.noindex.add(rel)
        if base and not rel.endswith(".html"):
            url = base + self.prefixe + rel
            out += [f'<link rel="canonical" href="{url}">', f'<meta property="og:url" content="{url}">']
        # hreflang : langues où la page est indexable ; aucun si elle ne l'est qu'ici
        langs = [lg for lg in self.langues if rel not in self.noindex_autres.get(lg, ())]
        if base and not rel.endswith(".html") and not self.en_francais(etat) and len(langs) > 1:
            out += [f'<link rel="alternate" hreflang="{lg}" href="{base}{prefixe(lg)}{rel}">' for lg in langs]
            out.append(f'<link rel="alternate" hreflang="x-default" href="{base}{rel}">')
        out += ['<meta property="og:type" content="website">',
                f'<meta property="og:locale" content="{self.t("og_locale")}">',
                f'<meta property="og:site_name" content="{esc(self.t("titre_site"))}">',
                f'<meta property="og:title" content="{esc(titre)}">',
                f'<meta property="og:description" content="{esc(desc)}">']
        if base:
            out += [f'<meta property="og:image" content="{base}assets/og-{self.lang}.png">',
                    '<meta property="og:image:width" content="1200">',
                    '<meta property="og:image:height" content="630">',
                    f'<meta property="og:image:alt" content="{esc(self.t("image_partage_alt"))}">',
                    '<meta name="twitter:card" content="summary_large_image">']
        for bloc in (jsonld if isinstance(jsonld, list) else [jsonld] if jsonld else []):
            data = json.dumps(bloc, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
            out.append(f'<script type="application/ld+json">{data}</script>')
        return "\n".join(out)

    def balise_mesure(self, r):
        m = self.meta.get("matomo") or {}
        if not m.get("site_id"):
            return ""
        return (f'<script src="{r}assets/mesure.js?v={self.version_assets}" '
                f'data-matomo="{esc(m["url"])}" data-site="{m["site_id"]}" defer></script>')

    def org(self):
        return [{"@type": "Organization", "name": "Institut du Numérique Responsable (INR)",
                 "url": "https://institutnr.org/"},
                {"@type": "Organization", "name": "French Tech Corporate Community (FTCC)"}]

    def bandeau(self, rel, ra, etat, titre=""):
        """Bandeau des pages traduites : statut de la traduction, lien vers la page française ;
        « travaux en cours » et lien de retour si data/langues.yml le demande."""
        if self.lang == "fr":
            return ""
        b = self.i18n["bandeau"]
        fr = self.urls(rel, ra)[1]["fr"]
        if rel == "404.html":
            fr = "/"   # la 404 française n'a pas de sens comme équivalent : accueil
        lignes = [f'<p>{self.t("bandeau.traduction", version=self.meta["version"])} '
                  f'<a href="{fr}" hreflang="fr" lang="fr">{b["lien_fr"]}</a></p>']
        if etat in ("non_traduite", "perimee"):
            lignes.append(f'<p class="etat-page">{b[etat]}</p>')
        if self.travaux:
            m = re.fullmatch(r"clausier/clauses/([^/]+)/", rel)
            url = (self.meta["liens"]["site"] or "/") + self.prefixe + ("" if rel == "404.html" else rel)
            lien = retours.mailto(self.meta["contact"]["propositions"], self.lang,
                                  m.group(1) if m else titre, url, self.i18n, titre=titre)
            lignes.append('<p class="travaux">' + self.t("bandeau.travaux", lien=f'<a href="{esc(lien)}">'
                          f'{esc(b["retour"])}</a>') + "</p>")
        return f'<div class="bandeau-trad" role="note">{"".join(lignes)}</div>\n'

    def date_lisible(self, iso):
        a, m, j = iso.split("-")
        return self.t("format_date", j=int(j), mois=self.i18n["mois"][int(m) - 1], a=a)

    def write(self, rel, body, titre, desc="", actif="", jsonld=None, etat=None, sources=()):
        """Écrit une page. rel : chemin relatif à la racine de la langue.

        etat : état de traduction du texte de la page (voir clausier.ETATS), pour le bandeau."""
        etat = etat or ("fr" if self.lang == "fr" else "traduite")
        depth = (self.prefixe + rel).count("/")
        # la page 404 est servie à n'importe quelle profondeur : chemins absolus
        ra = "/" if rel == "404.html" else "../" * depth   # racine des ressources partagées
        r = ra + self.prefixe                                # racine de la langue
        desc = (self.i18n.get("descriptions") or {}).get(rel) or desc or self.t("description")
        # date de mise à jour : sources de la page, à défaut tout le contenu (Git)
        date = clausier.date_maj(*sources) if sources else None
        date = date or clausier.date_maj()
        self.titres[rel] = titre
        if date:
            self.dates[rel] = date
            body += (f'\n<p class="maj discret">{self.t("mise_a_jour", date=f"<time datetime=\"{date}\">"
                     + self.date_lisible(date) + "</time>")}</p>')
        g = self.i18n["gabarit"]
        nav = [("", g["nav"]["accueil"]), ("clausier/", g["nav"]["clausier"]),
               ("mode-emploi/", g["nav"]["mode_emploi"]), ("a-propos/", g["nav"]["a_propos"]),
               ("contribuer/", g["nav"]["contribuer"])]
        items = "".join(
            f'<li><a href="{r}{h}"{" aria-current=\"page\"" if actif == h else ""}>{esc(t)}</a></li>'
            for h, t in nav)
        sel_cur = ' aria-current="page"' if actif == "selection/" else ""
        items += (f'<li><a href="{r}selection/"{sel_cur}>{g["nav"]["selection"]} '
                  f'<span class="compteur" data-compteur hidden>0</span></a></li>')
        depot = self.meta["depot"]["url"]
        lien_depot = self.t("gabarit.depot", url=depot) if depot else self.t("gabarit.depot_absent")
        page_inr = self.meta["liens"]["page_inr"]
        if page_inr:
            lien_depot = self.t("gabarit.page_inr", url=page_inr) + lien_depot
        lic = self.meta["licence_contenu"]
        pied = self.t("gabarit.pied", version=self.meta["version"], licence_url=lic["url"],
                      licence_court=lic["court"], r=r, contact=self.meta["contact"]["propositions"],
                      liens=lien_depot)
        sep = self.t("separateur_titre")
        # ordre fixe : la langue courante garde sa place, sans lien, pour que le menu ne bouge pas
        autres_urls = self.urls(rel, ra)[1]
        bascule = '<p class="langue">' + " · ".join(
            f'<span class="bascule courante" aria-current="true" lang="{lg}">{self.noms_langues[lg]}</span>'
            if lg == self.lang else
            f'<a class="bascule" href="{autres_urls[lg]}" hreflang="{lg}" lang="{lg}">{self.noms_langues[lg]}</a>'
            for lg in self.langues) + "</p>"
        page = f"""<!doctype html>
<html lang="{self.t("lang")}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(titre)}{"" if titre == self.t("titre_site") else sep + self.t("titre_site")}</title>
<meta name="description" content="{esc(desc)}">
{self.head_seo(rel, titre, desc, jsonld, etat)}
<link rel="stylesheet" href="{ra}assets/style.css?v={self.version_assets}">
<script src="{ra}assets/js.js?v={self.version_assets}"></script>
<script src="{ra}assets/i18n.js?v={self.version_assets}" defer></script>
<script src="{ra}assets/clausier.js?v={self.version_assets}" defer></script>
{self.balise_mesure(ra)}
</head>
<body>
<a class="evitement" href="#contenu">{g["evitement"]}</a>
<header class="entete"><div class="entete-int">
<a class="marque" href="{r}">{self.t("gabarit.marque", version=self.meta["version"])}</a>
<nav class="nav" aria-label="{g["nav_label"]}"><ul>{items}</ul></nav>
{bascule}
</div></header>
<main id="contenu">
{self.bandeau(rel, ra, etat, titre)}{body}
</main>
<footer class="pied"><div class="pied-int">
{pied}
</div></footer>
</body>
</html>
"""
        base = self.out / self.prefixe
        path = base / rel / "index.html" if not rel.endswith(".html") else base / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(page, encoding="utf-8")

    def ligne(self, c, r):
        pre = self.precision(c)
        precis = f'<span class="precis">{esc(pre)}</span>' if pre else ""
        cls, marque = "ligne", ""
        if c.etat in ("non_traduite", "perimee"):
            cls += " " + c.etat.replace("_", "-")
            marque = f'<span class="etat-trad">{self.t("etats." + c.etat)}</span>'
        lang = ' lang="fr"' if self.en_francais(c.etat) else ""
        return (f'<li class="{cls}" data-id="{c.id}" data-segment="{c["segment"]}" data-phase="{c["phase"]}">'
                f'<span class="ident">{c.id}</span>'
                f'<span><a class="titre" href="{r}clausier/clauses/{c.id}/"{lang}>{esc(c["titre"])}</a>{precis}{marque}</span>'
                f'<button type="button" class="retenir" data-id="{c.id}" aria-pressed="false">'
                f'<span class="etat">{self.t("retenir")}</span><span class="sr-only"> {c.id}</span></button></li>')

    def liste_section(self, num, r):
        items = "".join(self.ligne(c, r) for c in self.clauses if c["section"] == num)
        return f'<ul class="liste">{items}</ul>' if items else ""

    # ------------------------------------------------------------ pages
    def accueil(self):
        r = ""
        lignes, tot = [], {"questionnaire": 0, "exigences": 0}
        for s in self.segs["segments"]:
            cells = []
            for ph in ("questionnaire", "exigences"):
                n = sum(1 for c in self.clauses if c["segment"] == s["slug"] and c["phase"] == ph)
                tot[ph] += n
                aria = self.t("accueil.cellule_aria", n=n, segment=esc(s["libelle"]),
                             phase=self.t("accueil.phases." + ph))
                cells.append(f'<td><a href="clausier/?segment={s["slug"]}&amp;phase={ph}" '
                             f'aria-label="{aria}">{n}</a></td>' if n
                             else f'<td><span class="vide" aria-label="{self.t("accueil.cellule_vide")}">–</span></td>')
            lignes.append(f'<tr><th scope="row"><a href="clausier/segments/{s["slug"]}/">'
                          f'{s["numero"]}. {esc(s["libelle"])}</a></th>{"".join(cells)}</tr>')
        membres = self.meta["liens"]["espace_membre_classeur"]
        intro = self.t("accueil.intro", n=len(self.clauses), membres=membres, ra="../" * self.prefixe.count("/"),
                       pdf=PDF_V2.name, taille=self.taille(PDF_V2))
        body = f"""
<div class="accueil">
<div>
{intro}
</div>
<table class="matrice">
{self.t("accueil.matrice")}
<tbody>{"".join(lignes)}</tbody>
<tfoot><tr><th scope="row">{self.t("accueil.total")}</th><td>{tot["questionnaire"]}</td><td>{tot["exigences"]}</td></tr></tfoot>
</table>
</div>
{self.t("accueil.suite")}
"""
        base = self.meta["liens"]["site"] or ""
        lic = self.meta["licence_contenu"]
        dataset = {
            "@context": "https://schema.org", "@type": "Dataset",
            "name": f'{self.meta["titre"]} V{self.meta["version"]}',
            "description": self.t("description"), "inLanguage": self.t("lang"), "version": self.meta["version"],
            "license": "https://creativecommons.org/licenses/by/4.0/",
            "creditText": lic["attribution"], "creator": self.org(),
            "keywords": self.t("accueil.mots_cles"),
            "isAccessibleForFree": True,
            "distribution": [
                {"@type": "DataDownload", "encodingFormat": "application/pdf",
                 "contentUrl": f"{base}telechargements/{PDF_V2.name}"},
                {"@type": "DataDownload", "encodingFormat": "application/json",
                 "contentUrl": f"{base}{self.prefixe}donnees/clauses.json"},
                {"@type": "DataDownload", "encodingFormat": "text/markdown",
                 "contentUrl": f"{base}{self.prefixe}llms-full.txt"}],
        }
        if base:
            dataset["@id"] = base + self.prefixe + "#dataset"
            dataset["url"] = base + self.prefixe
        if self.meta["depot"]["url"]:
            dataset["sameAs"] = [self.meta["depot"]["url"], self.meta["liens"]["page_inr"],
                                 self.meta["liens"]["data_gouv"]]
        self.write("", body, self.t("titre_site"), actif="", jsonld=dataset)

    def catalogue(self):
        r = "../"
        segs = "".join(f'<label><input type="checkbox" name="segment" value="{s["slug"]}" checked> '
                       f'{esc(s["libelle"])}</label>' for s in self.segs["segments"])
        phases = "".join(f'<label><input type="checkbox" name="phase" value="{k}" checked> '
                         f'{esc(v["libelle"])}</label>' for k, v in self.segs["phases"].items())
        groupes = []
        for s in self.segs["segments"]:
            secs = []
            for sec in s["sections"]:
                secs.append(f'<div data-groupe><h3>{esc(sec["titre_source"])}</h3>'
                            f'{self.liste_section(sec["numero"], r)}</div>')
            groupes.append(f'<section class="groupe" data-groupe aria-labelledby="g-{s["slug"]}">'
                           f'<h2 id="g-{s["slug"]}"><a href="segments/{s["slug"]}/">{s["numero"]}. '
                           f'{esc(s["libelle"])}</a></h2>{"".join(secs)}</section>')
        c_ = self.i18n["catalogue"]
        body = f"""
{self.t("catalogue.intro", n=len(self.clauses))}
<div class="catalogue">
<form id="filtres" class="filtres" role="search" data-donnees="../donnees/clauses.json" aria-label="{c_["filtres_label"]}">
<fieldset><legend><label for="q">{c_["rechercher"]}</label></legend>
<input type="search" id="q" name="q" placeholder="{c_["exemple"]}" autocomplete="off"></fieldset>
<fieldset><legend>{c_["partie"]}</legend>{phases}</fieldset>
<fieldset><legend>{c_["segment"]}</legend>{segs}</fieldset>
<button type="button" class="bouton second" data-reinit>{c_["tout_afficher"]}</button>
</form>
<div>
<p id="resultat" class="resultat" aria-live="polite"></p>
{"".join(groupes)}
</div>
</div>
"""
        self.write("clausier/", body, c_["titre"], actif="clausier/")

    def fiche(self, i, c):
        r = "../../../"
        seg = self.seg_by[c["segment"]]
        src = c["source"] or {}
        body_md = "\n\n".join(f"## {t}\n\n{m}" for t, m in c.rubriques)
        body_md += "".join(f"\n\n[^{n}]: {t}" for n, t in c.notes.items())
        rendu = md(body_md)
        notes = ""
        m = re.search(r'<div class="footnote">.*</div>\s*$', rendu, re.S)
        if m:
            notes, rendu = m.group(0).replace('class="footnote"', 'class="footnotes"'), rendu[:m.start()]
        blocs = re.split(r"(?=<h2>)", rendu)
        hors, niv, adapt = [], [], ""
        for b in blocs:
            if not b.strip():
                continue
            t = re.match(r"<h2>(.*?)</h2>", b)
            titre = html.unescape(t.group(1)) if t else ""
            champ = self.champ_de.get(titre)
            if champ in ("niveau_1", "niveau_2"):
                cls = "n1" if champ == "niveau_1" else "n2"
                niv.append(f'<section class="niveau {cls} contenu">{b}</section>')
            elif champ == "note_adaptation":
                # note de la version anglaise : explication, pas une obligation
                relire = (f'<p class="relecture discret">{esc(self.i18n["bandeau"]["relecture"])}</p>'
                          if c["relecture"] == "a_faire" else "")
                adapt = f'{relire}<aside class="adaptation contenu" aria-label="{esc(titre)}">{b}</aside>'
            else:
                hors.append(f'<section class="rubrique contenu">{b}</section>')
        texte = "".join(hors) + "\n" + (f'<div class="niveaux">{"".join(niv)}</div>' if niv else "") + "\n" + notes
        if self.en_francais(c.etat):
            texte = self.bloc(c.etat, texte)
        texte += adapt
        pre = self.precision(c)
        prev_c = self.clauses[i - 1] if i > 0 else None
        next_c = self.clauses[i + 1] if i + 1 < len(self.clauses) else None
        f = self.i18n["fiche"]
        voisin = lambda x, lab: (f'<a href="../{x.id}/">{lab} {x.id}</a>' if x else "<span></span>")  # noqa: E731
        sous = self.sous(c)
        sujet = self.t("fiche.sujet", id=c.id)
        modifs = journal_html(c["modifications"], c["modifications_traduites"], self.lang)
        page_pdf = self.t("fiche.page", page=src["page_pdf"]) if src.get("page_pdf") else ""
        repris = self.t("fiche.repris", version=esc(c["version"]))
        if src.get("page_pdf"):
            repris += self.t("fiche.repris_section", section=esc(src.get("section", "")), page=src.get("page_pdf"))
        body = f"""
<p class="fil"><a href="{r}clausier/">{f["fil"]}</a> / <a href="{r}clausier/segments/{seg["slug"]}/">{esc(seg["libelle"])}</a></p>
<div class="fiche-tete">
<span class="ident">{c.id}</span>
{self.bloc(c.etat, esc(c["titre"]), "h1")}
{self.bloc(c.etat, esc(pre), "p", ' class="chapo"') if pre else ""}
<ul class="meta">
<li><b>{f["segment"]}</b> {seg["numero"]}. {esc(seg["libelle"])}{(" / " + esc(sous)) if sous else ""}</li>
<li><b>{f["partie"]}</b> {esc(self.phase(c))}</li>
<li><b>{f["section"]}</b> {esc(c["section"])}{page_pdf}</li>
</ul>
<div class="actions"><button type="button" class="retenir" data-id="{c.id}" aria-pressed="false"><span class="etat">{self.t("retenir")}</span><span class="sr-only"> {c.id}</span></button></div>
</div>
{texte}
<aside class="trace" aria-label="{f["origine_label"]}">
<h2>{f["origine_titre"]}</h2>
<ul>
<li>{repris}.</li>
<li>{self.t("fiche.statut", statut=self.i18n["statuts"][c["statut"]])}</li>
{f"<li>{f['modifications']}<ul>{modifs}</ul></li>" if modifs else f"<li>{f['sans_modification']}</li>"}
<li><a href="mailto:{self.meta["contact"]["propositions"]}?subject={esc(sujet)}">{f["proposer"]}</a></li>
</ul>
</aside>
<nav class="voisins" aria-label="{f["voisins_label"]}">{voisin(prev_c, f["precedente"])}{voisin(next_c, f["suivante"])}</nav>
"""
        desc = self.t("fiche.description", id=c.id, titre=c["titre"], phase=self.phase(c), segment=seg["libelle"])
        if len(desc) > 165:   # titre long (traduction) : la description reste dans la fourchette SEO
            desc = resume(desc, 165)
        texte = " ".join(clausier.md_to_plain(c.par_champ[ch]) for ch in ("exigences", "questions", "niveau_1")
                         if c.par_champ.get(ch))
        debut = self.t("fiche.description_seo", id=c.id, titre=c["titre"], extrait="")
        if texte and len(debut) < 140:
            desc = self.t("fiche.description_seo", id=c.id, titre=c["titre"], extrait=resume(texte, 160 - len(debut)))
        base = self.meta["liens"]["site"] or ""
        ld = {"@context": "https://schema.org", "@type": "CreativeWork", "identifier": c.id,
              "name": f"{c.id} — {c['titre']}", "description": desc, "inLanguage": self.t("lang"),
              "genre": f["genre"], "about": seg["titre_source"],
              "license": "https://creativecommons.org/licenses/by/4.0/",
              "creditText": self.meta["licence_contenu"]["attribution"], "creator": self.org()}
        if base:
            ld["url"] = f"{base}{self.prefixe}clausier/clauses/{c.id}/"
            # Référence au Dataset de l'accueil par son @id : un nœud Dataset partiel serait
            # signalé par Google comme jeu de données sans description, licence ni créateur.
            ld["isPartOf"] = {"@id": f"{base}{self.prefixe}#dataset"}
        blocs = [ld]
        if base:
            racine = base + self.prefixe
            fil = [(self.i18n["fiche"]["fil"], f"{racine}clausier/"),
                   (seg["libelle"], f"{racine}clausier/segments/{seg['slug']}/"),
                   (f"{c.id} {c['titre']}", ld["url"])]
            blocs.append({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": i, "name": nom, "item": url}
                for i, (nom, url) in enumerate(fil, 1)]})
        sources = [p for p in (c.path, c.source_fr) if p]
        if clausier.date_maj(*sources):
            ld["dateModified"] = clausier.date_maj(*sources)
        self.write(f"clausier/clauses/{c.id}/", body, f"{c.id} {c['titre']}", desc, actif="clausier/",
                   jsonld=blocs, etat=c.etat, sources=sources)

    def segment(self, s):
        r = "../../../"
        meta, body, etat = clausier.load_page_lang("segments", s["slug"], self.lang)
        def remplace(m):
            return "\n\n" + self.liste_section(m.group(1), r) + "\n\n"
        body = re.sub(r'\[([^\]]+)\]\(#_bookmark0\)', r"\1", body)  # signet ODT sans cible (D-05)
        parts = re.split(r'(<!-- clauses section="[^"]+" -->)', body)
        rendu = "".join(
            (self.liste_section(re.search(r'"(.+)"', p).group(1), r) if p.startswith("<!--") else md(p))
            for p in parts)
        page = f"""
<p class="fil"><a href="{r}clausier/">{self.t("segment.fil")}</a></p>
<h1>{s["numero"]}. {esc(s["libelle"])}</h1>
<p class="discret">{self.t("segment.titre_v2", titre=esc(meta["titre_source"]))}</p>
{self.bloc(etat, rendu, attrs=' class="contenu texte-large"')}
"""
        n = sum(1 for c in self.clauses if c["segment"] == s["slug"])
        desc = self.t("segment.description", libelle=s["libelle"], n=n)
        self.write(f"clausier/segments/{s['slug']}/", page, s["libelle"], desc, actif="clausier/", etat=etat,
                   sources=self.sources_page("segments", s["slug"]))

    def sources_page(self, kind, name):
        """Fichiers français et traduit d'une page : leur dernière modification date la page."""
        return [p for p in (clausier.CONTENT / kind / f"{name}.md",
                            clausier.CONTENT / self.lang / kind / f"{name}.md") if p.exists()]

    def page_md(self, rel, kind, name, titre, intro="", actif="", jsonld=None):
        meta, body, etat = clausier.load_page_lang(kind, name, self.lang)
        self.write(rel, f'<div class="texte contenu"><h1>{esc(titre)}</h1>{intro}{self.bloc(etat, md(body))}</div>',
                   titre, meta.get("description", ""), actif, etat=etat, jsonld=jsonld,
                   sources=self.sources_page(kind, name))

    def faq(self):
        """Questions fréquentes : chaque titre « ## » est une question, le texte qui suit sa réponse."""
        _, body, _ = clausier.load_page_lang("site", "faq", self.lang)
        questions = []
        for bloc in re.split(r"^## ", body, flags=re.M)[1:]:
            question, _, reponse = bloc.partition("\n")
            texte = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", md(reponse))).strip()
            questions.append({"@type": "Question", "name": question.strip(),
                              "acceptedAnswer": {"@type": "Answer", "text": html.unescape(texte)}})
        ld = {"@context": "https://schema.org", "@type": "FAQPage", "inLanguage": self.t("lang"),
              "mainEntity": questions}
        self.page_md("faq/", "site", "faq", self.i18n["pages"]["faq"], jsonld=ld)

    def pages(self):
        pg = self.i18n["pages"]
        for name, cle, actif in [("mode-emploi", "mode_emploi", "mode-emploi/"),
                                 ("methodologie", "methodologie", ""),
                                 ("contribuer", "contribuer", "contribuer/"),
                                 ("mentions-legales", "mentions_legales", ""),
                                 ("accessibilite", "accessibilite", ""),
                                 ("cookies", "cookies", "")]:
            self.page_md(f"{name}/", "site", name, pg[cle], actif=actif)
        src_note = pg["note_source"]
        self.page_md("comment-lire/", "pages", "comment-lire", pg["comment_lire"], src_note)
        self.page_md("sources/", "pages", "sources-documentaires", pg["sources"], src_note)
        _, enjeux, e1 = clausier.load_page_lang("pages", "enjeux-et-objectifs", self.lang)
        _, approche, e2 = clausier.load_page_lang("pages", "approche", self.lang)
        self.write("a-propos/", f'<div class="texte contenu"><h1>{pg["a_propos_h1"]}</h1>{src_note}'
                   f'<h2>{pg["enjeux"]}</h2>{self.bloc(e1, md(enjeux))}'
                   f'<h2>{pg["approche"]}</h2>{self.bloc(e2, md(approche))}</div>',
                   pg["a_propos"], actif="a-propos/", etat=pire(e1, e2))
        # lexique
        lex = clausier.load_yaml("lexique.yml", self.lang)
        cats, html_lex = [], []
        for t in lex["termes"]:
            if t["categorie"] not in cats:
                cats.append(t["categorie"])
        for cat in cats:
            items = "".join(f"<dt>{esc(t['terme'] or '')}</dt><dd>{md(t['definition'])[3:-4]}</dd>"
                            for t in lex["termes"] if t["categorie"] == cat)
            html_lex.append(f"<h2>{esc(cat)}</h2><dl class=\"lexique\">{items}</dl>")
        e_lex = "fr" if self.lang == "fr" else clausier.etat_yaml("lexique.yml", self.lang)
        corps_lex = self.bloc(e_lex, f'<p>{esc(lex["introduction"])}</p>{"".join(html_lex)}')
        self.write("lexique/", f'<div class="texte contenu"><h1>{pg["lexique"]}</h1>{src_note}'
                   f'{corps_lex}</div>', pg["lexique"], etat=e_lex)
        # crédits
        _, remerciements, e_rem = clausier.load_page_lang("pages", "remerciements", self.lang)
        lic = self.meta["licence_contenu"]
        corps = self.t("pages.credits_corps", remerciements=self.bloc(e_rem, md(remerciements)), mention=esc(lic["mention"]),
                       licence_url=lic["url"], licence_court=lic["court"], attribution=esc(lic["attribution"]))
        self.write("credits/", f"""<div class="texte contenu"><h1>{pg["credits"]}</h1>
{corps}
</div>""", pg["credits"], etat=e_rem)
        # versions
        chg = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        chg = re.sub(r"\A# .*\n", "", chg)
        e_chg = "fr" if self.lang == "fr" else "non_traduite"   # CHANGELOG.md : français seulement
        self.write("versions/", f'<div class="texte contenu"><h1>{pg["versions"]}</h1>{self.bloc(e_chg, md(chg))}</div>',
                   pg["versions"], etat=e_chg)

    def references(self):
        """Liste commune des références citées (data/references-citees.yml), titres dans la langue."""
        import references
        pg = self.i18n["pages"]
        donnees, cites = references.charger(), references.liens_cites()
        pages = {"enjeux-et-objectifs": ("a-propos/", pg["a_propos"]), "approche": ("a-propos/", pg["a_propos"]),
                 "sources-documentaires": ("sources/", pg["sources"]), "sources": ("sources/", pg["sources"]),
                 "comment-lire": ("comment-lire/", pg["comment_lire"]), "lexique": ("lexique/", pg["lexique"])}
        segs = {s["slug"]: s["libelle"] for s in self.segs["segments"]}

        def lien(nom):
            if re.fullmatch(r"[A-Z]+-[QE]-\d+", nom):
                return f'<a href="../clausier/clauses/{nom}/">{nom}</a>'
            if nom in segs:
                return f'<a href="../clausier/segments/{nom}/">{esc(segs[nom])}</a>'
            if nom in pages:
                return f'<a href="../{pages[nom][0]}">{esc(pages[nom][1])}</a>'
            return esc(pg["references_document_v2"])

        def titre(r):   # titre dans la langue, à défaut l'anglais, puis le français
            return r.get(f"titre_{self.lang}") or r.get("titre_en") or r["titre_fr"]

        blocs = []
        for cat in donnees["categories"]:
            items = []
            for r in sorted((r for r in donnees["references"] if r["categorie"] == cat["id"]),
                            key=lambda r: titre(r).lower()):
                cits = references.citations(r, cites)
                noms = sorted({n for _, n in cits}, key=lambda n: (not re.fullmatch(r"[A-Z]+-[QE]-\d+", n), n))
                liens = ", ".join(dict.fromkeys(lien(n) for n in noms))
                note = (f' ({esc(pg["references_note_en"])})'
                        if self.lang == "fr" and not any(lg == "fr" for lg, _ in cits) else "")
                items.append(f'<li><a href="{esc(r["url"])}">{esc(titre(r))}</a>'
                             f'<br><span class="discret">{esc(pg["references_cite"])} {liens}{note}</span></li>')
            blocs.append(f'<h2>{esc(cat.get(self.lang) or cat["en"])}</h2><ul class="references">{"".join(items)}</ul>')
        self.write("references/", f'<div class="texte contenu"><h1>{pg["references"]}</h1>'
                   f'{pg["references_intro"]}{"".join(blocs)}</div>', pg["references"])

    def selection(self):
        body = "\n" + self.t("selection.corps", membres=self.meta["liens"]["espace_membre_classeur"]) + "\n"
        self.write("selection/", body, self.t("selection.titre"), actif="selection/")

    def donnees(self):
        colonnes = clausier.load_yaml("colonnes.yml", self.lang)
        champ = {r["titre"]: r["champ"] for r in colonnes["rubriques"]}
        champs = colonnes["champs"]
        d = {
            "titre": self.meta["titre"] + " V" + self.meta["version"],
            "source": self.t("donnees.source", version=self.meta["version"]),
            "licence": self.meta["licence_contenu"]["mention"] + self.t("donnees.a_citer")
                       + self.meta["licence_contenu"]["attribution"],
            "champs": champ,
            "colonnes_csv": [[k, v] for k, v in champs.items()],
            "clauses": [{
                "id": c.id, "titre": c["titre"], "segment": self.seg_by[c["segment"]]["libelle"],
                "sous_segment": self.sous(c), "phase": self.phase(c), "section": c["section"],
                "url": f"clausier/clauses/{c.id}/",
                "rubriques": [[t, m] for t, m in c.rubriques], "notes": c.notes,
                **({"etat": c.etat} if self.lang != "fr" else {}),
            } for c in self.clauses],
        }
        p = self.out / self.prefixe / "donnees/clauses.json"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    def llms(self):
        """llms.txt (index) et llms-full.txt (texte intégral) de la langue, à sa racine."""
        base = self.meta["liens"]["site"]
        lic = self.meta["licence_contenu"]
        L = self.i18n["llms"]
        racine = (base or "") + self.prefixe
        b = racine
        idx = [f"# {self.meta['titre']} V{self.meta['version']}", "",
               f"> {self.t('description')}", "",
               L["presentation"], "",
               self.t("llms.licence", nom=lic["nom"], attribution=lic["attribution"]), "",
               L["documents"], "",
               f"- [{L['texte_integral']}]({b}llms-full.txt)",
               f"- [{L['classeur']}]({self.meta['liens']['espace_membre_classeur']})",
               f"- [{L['pdf']}]({base or ''}telechargements/{PDF_V2.name})",
               f"- [{L['json']}]({b}donnees/clauses.json)",
               f"- [{L['comment_lire']}]({b}comment-lire/)",
               f"- [{L['page_inr']}]({self.meta['liens']['page_inr']})"]
        if self.meta["depot"]["url"]:
            idx.append(f"- [{L['depot']}]({self.meta['depot']['url']})")
        full = [f"# {self.t('llms.titre_complet', titre=self.meta['titre'] + ' V' + self.meta['version'])}", "",
                self.t("llms.citer", mention=lic["mention"], attribution=lic["attribution"]), ""]
        for s_ in self.segs["segments"]:
            idx += ["", f"## {s_['numero']}. {s_['libelle']}", ""]
            full += [f"# {s_['titre_source']}", ""]
            for sec in s_["sections"]:
                full += [f"## {sec['titre_source']}", ""]
                for c in (x for x in self.clauses if x["section"] == sec["numero"]):
                    idx.append(f"- [{c.id} — {c['titre']}]({b}clausier/clauses/{c.id}/): {self.phase(c)}")
                    full += [f"### {c.id} — {c['titre']}", "",
                             self.t("llms.ligne_clause",
                                    segment=s_["libelle"] + (" / " + self.sous(c) if self.sous(c) else ""),
                                    phase=self.phase(c), url=f"{b}clausier/clauses/{c.id}/"), ""]
                    if self.en_francais(c.etat):
                        # pas de doublon du texte français : renvoi vers la page française
                        full += [self.t("llms.non_traduite", url=f"{base or '/'}clausier/clauses/{c.id}/"), ""]
                        continue
                    for t, m in c.rubriques:
                        full += [f"#### {t}", "", m, ""]
                    full += [f"[^{n}]: {t}" for n, t in c.notes.items()]
                    if c.notes:
                        full.append("")
        for lg in self.autres:
            idx += ["", clausier.load_yaml(f"i18n/{lg}.yml")["llms"]["renvoi"].format(b=base or "/")]
        (self.out / self.prefixe / "llms.txt").write_text("\n".join(idx) + "\n", encoding="utf-8")
        (self.out / self.prefixe / "llms-full.txt").write_text("\n".join(full) + "\n", encoding="utf-8")

    def build(self):
        """Pages de la langue dans out/<prefixe>. Les fichiers communs : voir build_all."""
        self.accueil()
        self.catalogue()
        for i, c in enumerate(self.clauses):
            self.fiche(i, c)
        for s in self.segs["segments"]:
            self.segment(s)
        self.pages()
        self.faq()
        self.references()
        self.selection()
        self.donnees()
        # la 404 est servie à n'importe quelle profondeur : liens absolus
        self.write("404.html", self.t("page_404.corps", r="/" + self.prefixe), self.t("page_404.titre"))
        self.plan()
        self.llms()

    def plan(self):
        """Plan du site : chaque page indexable, avec sa date de mise à jour.

        Version lisible de sitemap.xml : Chrome n'applique plus de feuille XSL aux fichiers XML."""
        p = self.i18n["plan"]
        groupes = {"pages": [], "segments": [], "clauses": []}
        for rel, titre in self.titres.items():
            if rel in ("404.html", "selection/") or rel in self.noindex:
                continue
            cle = ("clauses" if rel.startswith("clausier/clauses/")
                   else "segments" if rel.startswith("clausier/segments/") else "pages")
            groupes[cle].append((rel, titre))
        groupes["pages"].sort(key=lambda x: (x[0] != "", x[1].casefold()))
        groupes["segments"].sort(key=lambda x: x[1].casefold())
        groupes["clauses"].sort()

        def item(rel, titre):
            d = self.dates.get(rel)
            date = f' <span class="discret">({self.date_lisible(d)})</span>' if d else ""
            if d:
                date = date.replace(self.date_lisible(d), f'<time datetime="{d}">{self.date_lisible(d)}</time>')
            return f'<li><a href="../{rel}">{esc(titre)}</a>{date}</li>'

        corps = "".join(f'<h2>{p[cle]}</h2><ul>{"".join(item(*x) for x in groupes[cle])}</ul>'
                        for cle in groupes if groupes[cle])
        self.write("plan-du-site/", f'<div class="texte contenu"><h1>{p["titre"]}</h1>{corps}</div>', p["titre"])


def robots_et_sitemap(out, sites):
    """robots.txt, sitemap.xml et clé IndexNow : communs aux deux langues."""
    fr = sites[0]
    base = fr.meta["liens"]["site"]
    pages = sorted(p.relative_to(out).parent.as_posix() for p in out.rglob("index.html"))
    exclues = {prefixe(s.lang) + "selection" for s in sites}   # page propre au navigateur
    exclues |= {(prefixe(s.lang) + rel).rstrip("/") or "." for s in sites for rel in s.noindex}
    pages = ["" if p == "." else p + "/" for p in pages if p not in exclues]
    robots = [fr.i18n["llms"]["robots_entete"], "User-agent: *", "Allow: /", ""]
    for s in sites:
        robots += [s.i18n["llms"]["robots_index"], s.i18n["llms"]["robots_complet"]]
    if base:
        robots += ["", f"Sitemap: {base}sitemap.xml"]
        dates = {prefixe(s.lang) + rel: d for s in sites for rel, d in s.dates.items()}
        defaut = clausier.date_maj()
        urls = "".join(f"<url><loc>{base}{p}</loc>"
                       + (f"<lastmod>{dates.get(p) or defaut}</lastmod>" if dates.get(p) or defaut else "")
                       + "</url>" for p in pages)
        (out / "sitemap.xml").write_text(
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>\n',
            encoding="utf-8")
    (out / "robots.txt").write_text("\n".join(robots) + "\n", encoding="utf-8")
    if fr.meta.get("indexnow_cle"):
        cle = fr.meta["indexnow_cle"]
        (out / f"{cle}.txt").write_text(cle, encoding="utf-8")


def build_all(out):
    """Site complet : français à la racine de out, anglais dans out/en/, fichiers communs.

    Renvoie le nombre de pages HTML."""
    out = Path(out)
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    shutil.copytree(ASSETS, out / "assets")
    (out / "assets/i18n.js").write_text(i18n_js(), encoding="utf-8")
    dl = out / "telechargements"
    dl.mkdir()
    # Le classeur Excel n'est pas publié sur le site : il est réservé aux adhérents
    # (espace membre, liens.espace_membre_classeur dans data/metadata.yml).
    shutil.copy2(PDF_V2, dl / PDF_V2.name)
    langues = clausier.langues_site()
    traductions = [Site(out, lang) for lang in langues[1:]]
    for t in traductions:   # traductions d'abord : leurs pages noindex sortent des hreflang
        t.build()
    if len(traductions) > 1:
        # une traduction exclut aussi les pages noindex des autres : second passage
        noindex = {t.lang: t.noindex for t in traductions}
        traductions = [Site(out, t.lang) for t in traductions]
        for t in traductions:
            t.noindex_autres = {lg: n for lg, n in noindex.items() if lg != t.lang}
            t.build()
    fr = Site(out, "fr")
    fr.noindex_autres = {t.lang: t.noindex for t in traductions}
    fr.build()
    sites = [fr] + traductions
    for site in sites:
        if site.prefixe:
            # page d'erreur dans la langue du dossier (Apache, hébergement OVH)
            (out / site.prefixe / ".htaccess").write_text(
                f"# Généré par scripts/build_site.py : page d'erreur de la version {site.lang}.\n"
                f"ErrorDocument 404 /{site.prefixe}404.html\n", encoding="utf-8")
    robots_et_sitemap(out, sites)
    (out / ".nojekyll").write_text("", encoding="utf-8")
    shutil.copy2(ROOT / "site/htaccess", out / ".htaccess")
    return len(list(out.rglob("*.html")))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "dist/site"))
    a = ap.parse_args(argv)
    n = build_all(Path(a.out))
    print(f"{n} pages -> {Path(a.out)}")


if __name__ == "__main__":
    main()

# -*- coding: utf-8 -*-
"""Liste commune des références citées par le clausier (data/references-citees.yml).

Une seule liste pour toutes les langues : chaque référence a un titre français, un titre
anglais et, au besoin, un titre_<lang>. Les citations sont calculées à partir du contenu :
adresses trouvées dans les clauses, les introductions de segments et les pages (toutes
langues), les lexiques et
les sources du V2. Une référence citée par son nom, sans lien, est retrouvée par ses
« motifs » (expressions régulières cherchées dans les mêmes textes). Les licences Creative
Commons ne sont pas des références.

Usage : import references ; references.charger(), references.liens_cites().
"""
import re
from collections import defaultdict
from functools import lru_cache

import clausier

ROOT = clausier.ROOT
FICHIER = ROOT / "data/references-citees.yml"
URL = re.compile(r"https?://[^\s)<>\"\]]+")
EXCLUS = ("creativecommons.org",)


def charger():
    import yaml
    return yaml.safe_load(FICHIER.read_text(encoding="utf-8"))


def adresses(ref):
    """Adresse principale et variantes (lien coupé ou encodé autrement dans le V2)."""
    return [ref["url"]] + list(ref.get("variantes") or [])


def _corps(texte):
    """Texte sans l'en-tête YAML : un journal de modifications n'est pas une citation."""
    if texte.startswith("---"):
        parties = texte.split("\n---", 1)
        return parties[1] if len(parties) == 2 else texte
    return texte


def _sources(content, data):
    for lang in clausier.LANGUES:
        base = content if lang == "fr" else content / lang
        for kind in ("clauses", "segments", "pages"):
            for p in sorted((base / kind).rglob("*.md")):
                yield lang, p.stem, _corps(p.read_text(encoding="utf-8"))
    for name in ("lexique.yml", "references.yml"):
        for lang in clausier.LANGUES:
            p = data / name if lang == "fr" else data / lang / name
            if p.exists():
                yield lang, "sources" if name == "references.yml" else "lexique", p.read_text(encoding="utf-8")


@lru_cache(maxsize=4)
def _lire(content, data):
    return tuple(_sources(content, data))


def _textes():
    """Textes du contenu courant (clausier.CONTENT, DATA : le bac à sable des tests les change)."""
    return _lire(clausier.CONTENT, clausier.DATA)



def liens_cites():
    """{adresse: {(langue, nom)}} pour chaque adresse citée dans le contenu."""
    cites = defaultdict(set)
    for lang, nom, texte in _textes():
        for u in URL.findall(texte):
            u = u.rstrip(".,;:'")
            if not any(x in u for x in EXCLUS):
                cites[u].add((lang, nom))
    return dict(cites)


def citations(ref, cites):
    """Citations d'une référence : [(langue, nom)] triées, par lien ou par motif (nom cité)."""
    res = set()
    for u in adresses(ref):
        res |= cites.get(u, set())
    motifs = [re.compile(m) for m in ref.get("motifs") or []]
    if motifs:
        res |= {(lang, nom) for lang, nom, texte in _textes() if any(m.search(texte) for m in motifs)}
    return sorted(res)

# -*- coding: utf-8 -*-
"""Contrôle des adresses citées comme sources dans un glossaire de traduction.

Usage : python scripts/controle_sources.py data/nl/glossaire-traduction.yml

Lit toutes les adresses des listes « sources » (bloc « adaptations »), les demande une à une
(requête HEAD, puis GET si le serveur refuse HEAD), avec un User-Agent de navigateur générique.
Affiche les adresses en échec ; code de sortie 1 s'il y en a au moins une.

Certains sites (EUR-Lex, ISO, W3C) renvoient à tout client automatique un défi anti-robot,
reconnaissable à son en-tête (« x-amzn-waf-action: challenge », « cf-mitigated: challenge »).
Ces adresses sont listées à part, « à vérifier dans un navigateur », sans compter comme échec :
le script ne peut ni les confirmer ni les infirmer.
"""
import sys
import urllib.error
import urllib.request
from pathlib import Path

import yaml

USER_AGENT = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/120.0 Safari/537.36")
DELAI = 15  # secondes


def adresses(donnees):
    """Adresses des listes « sources » du bloc « adaptations », sans doublon, dans l'ordre."""
    vues = []
    for entree in (donnees or {}).get("adaptations") or []:
        for url in entree.get("sources") or []:
            if url not in vues:
                vues.append(url)
    return vues


DEFIS = {"x-amzn-waf-action": "challenge", "cf-mitigated": "challenge"}


def classer(code, entetes):
    """« ok » (200), « defi » (défi anti-robot reconnu à son en-tête) ou « echec »."""
    if code == 200:
        return "ok"
    entetes = {k.lower(): str(v).lower() for k, v in (entetes or {}).items()}
    if any(entetes.get(cle) == valeur for cle, valeur in DEFIS.items()):
        return "defi"
    return "echec"


def statut(url):
    """(code HTTP final, en-têtes) ; HEAD d'abord, GET si HEAD n'aboutit pas à 200."""
    derniere = (None, {})
    for methode in ("HEAD", "GET"):
        req = urllib.request.Request(url, method=methode, headers={
            "User-Agent": USER_AGENT, "Accept": "text/html,application/pdf,*/*"})
        try:
            with urllib.request.urlopen(req, timeout=DELAI) as rep:
                if rep.status == 200:
                    return rep.status, dict(rep.headers)
                derniere = (rep.status, dict(rep.headers))
        except urllib.error.HTTPError as e:
            derniere = (e.code, dict(e.headers or {}))
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            derniere = (f"erreur : {getattr(e, 'reason', e)}", {})
    return derniere


def main(argv):
    if len(argv) != 2:
        print(__doc__.strip().splitlines()[2])
        return 2
    donnees = yaml.safe_load(Path(argv[1]).read_text(encoding="utf-8"))
    urls = adresses(donnees)
    echecs, defis = [], []
    for url in urls:
        code, entetes = statut(url)
        etat = classer(code, entetes)
        if etat == "echec":
            echecs.append((url, code))
        elif etat == "defi":
            defis.append((url, code))
    for url, code in defis:
        print(f"DÉFI ANTI-ROBOT {code} {url} (à vérifier dans un navigateur)")
    for url, code in echecs:
        print(f"ÉCHEC {code} {url}")
    print(f"{len(urls)} adresses contrôlées : {len(urls) - len(echecs) - len(defis)} en 200, "
          f"{len(defis)} derrière un défi anti-robot, {len(echecs)} en échec.")
    return 1 if echecs else 0

if __name__ == "__main__":
    sys.exit(main(sys.argv))

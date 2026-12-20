# -*- coding: utf-8 -*-
"""Contrôle des chiffres d'une traduction : les nombres du français se retrouvent dans le texte traduit.

Pour chaque clause traduite, compare les nombres des rubriques (hors note d'adaptation) du
texte français et du texte traduit. Un nombre est « \\d+(?:[.,]\\d+)? », la virgule valant le point.

Usage : python scripts/controle_chiffres.py --lang nl
"""
import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import clausier  # noqa: E402

NOMBRE_RE = re.compile(r"\d+(?:[.,]\d+)?")


def nombres(textes):
    """Ensemble des nombres des textes, virgule décimale ramenée au point."""
    return {n.replace(",", ".") for t in textes for n in NOMBRE_RE.findall(t)}


def _rubriques(clause, lang):
    """Textes des rubriques de la clause, sauf la note d'adaptation."""
    champ_of = {r["titre"]: r["champ"] for r in clausier.load_yaml("colonnes.yml", lang)["rubriques"]}
    return [md for t, md in clause.rubriques if champ_of.get(t) != "note_adaptation"]


def ecarts(lang):
    """[(identifiant, nombres du français absents, nombres ajoutés)] des clauses traduites."""
    res = []
    for c in clausier.load_clauses(lang=lang):
        if c.lang != lang:
            continue
        fr = nombres(_rubriques(clausier.parse_clause(c.source_fr), "fr"))
        tr = nombres(_rubriques(c, lang))
        if fr != tr:
            res.append((c.id, fr - tr, tr - fr))
    return res


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--lang", required=True, choices=[x for x in clausier.LANGUES if x != "fr"])
    args = parser.parse_args()
    res = ecarts(args.lang)
    for ident, absents, ajoutes in res:
        print(f"{ident} : absents {sorted(absents)}, ajoutés {sorted(ajoutes)}")
    print(f"{len(res)} clause(s) avec écart de chiffres ({args.lang})")
    return 1 if res else 0


if __name__ == "__main__":
    sys.exit(main())

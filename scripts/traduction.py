# -*- coding: utf-8 -*-
"""Suivi de la traduction : textes manquants, périmés, clauses adaptées.

Un texte traduit porte l'empreinte (SHA-256) du fichier français qu'il traduit
(voir clausier.empreinte). Quand le français change, la traduction devient « périmée » :
il faut l'adapter, puis remettre son empreinte à jour.

Usage :
  python scripts/traduction.py etat                 # écrit docs/audit/rapport-traduction.md
  python scripts/traduction.py empreinte COM-E-01   # après revue de la traduction
  python scripts/traduction.py empreinte pages/approche
  python scripts/traduction.py empreinte data/lexique.yml
"""
import argparse
import re
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import clausier  # noqa: E402
from validate import TYPES_PAGES, YAML_TRADUITS, couverture  # noqa: E402

def rapport(lang):
    """Rapport d'une langue : rapport-traduction.md pour l'anglais, -<lang>.md sinon."""
    suffixe = "" if lang == "en" else f"-{lang}"
    return clausier.ROOT / f"docs/audit/rapport-traduction{suffixe}.md"
CLE_RE = re.compile(r"^([ \t]+)(source_sha256|date):.*$")


def _textes(lang):
    """[(cible, état)] des pages et fichiers YAML traduisibles."""
    out = []
    for kind in TYPES_PAGES:
        for src in sorted((clausier.CONTENT / kind).glob("*.md")):
            out.append((f"{kind}/{src.stem}", clausier.load_page_lang(kind, src.stem, lang)[2]))
    for name in YAML_TRADUITS:
        out.append((f"data/{name}", clausier.etat_yaml(name, lang)))
    return out


def etat(lang="en"):
    """État de la traduction : clés manquantes, perimees, adaptees (identifiants ou cibles),
    couverture (« n/total » des clauses publiées)."""
    clauses = clausier.published(clausier.load_clauses(lang=lang))
    res = {"manquantes": [], "perimees": [], "adaptees": []}
    for c in clauses:
        if c.etat == "non_traduite":
            res["manquantes"].append(c.id)
        elif c.etat == "perimee":
            res["perimees"].append(c.id)
        if c.lang == lang and c["adaptation"]:
            res["adaptees"].append(c.id)
    for cible, e in _textes(lang):
        if e == "non_traduite":
            res["manquantes"].append(cible)
        elif e == "perimee":
            res["perimees"].append(cible)
    res["couverture"] = couverture(lang)
    return res


def complete(lang="en"):
    """Vrai si rien n'est manquant ni périmé : condition de l'Excel et du PDF traduits."""
    e = etat(lang)
    return not e["manquantes"] and not e["perimees"]


def _fichiers(cible, lang):
    """(fichier traduit, fichier français) d'une cible : identifiant, kind/nom ou data/x.yml."""
    if cible.startswith("data/"):
        name = cible[len("data/"):]
        return clausier.DATA / lang / name, clausier.DATA / name
    if "/" in cible:
        kind, name = cible.split("/", 1)
        return clausier.CONTENT / lang / kind / f"{name}.md", clausier.CONTENT / kind / f"{name}.md"
    src = next((clausier.CONTENT / "clauses").rglob(f"{cible}.md"), None)
    if src is None:
        raise ValueError(f"clause française inconnue : {cible}")
    return clausier.CONTENT / lang / "clauses" / src.parent.name / src.name, src


def mettre_a_jour(cible, lang="en"):
    """Remplace l'empreinte (et la date) d'un fichier traduit par celle du français actuel."""
    tr, src = _fichiers(cible, lang)
    if not tr.exists():
        raise ValueError(f"aucune traduction pour {cible} : {tr}")
    texte = _maj_bloc(tr.read_text(encoding="utf-8"), clausier.empreinte(src), date.today().isoformat())
    if texte is None:
        raise ValueError(f"{tr} : pas de bloc « traduction: » avec « source_sha256 »")
    tr.write_text(texte, encoding="utf-8")
    return tr


def _maj_bloc(texte, sha, jour):
    """Met à jour source_sha256 et date dans le seul bloc « traduction: » de premier niveau
    (en-tête d'une page, racine d'un YAML). Renvoie None si le bloc ou l'empreinte manque."""
    lignes = texte.split("\n")
    try:
        debut = next(i for i, ligne in enumerate(lignes) if ligne.rstrip() == "traduction:")
    except StopIteration:
        return None
    vu_sha = False
    for i in range(debut + 1, len(lignes)):
        m = CLE_RE.match(lignes[i])
        if not lignes[i].startswith((" ", "\t")):
            break
        if m:
            valeur = sha if m.group(2) == "source_sha256" else jour
            vu_sha = vu_sha or m.group(2) == "source_sha256"
            lignes[i] = f"{m.group(1)}{m.group(2)}: '{valeur}'"
    return "\n".join(lignes) if vu_sha else None


def ecrire_rapport(out=None, lang="en"):
    out = out or rapport(lang)
    e = etat(lang)
    def liste(xs):
        return "\n".join(f"- {x}" for x in xs) or "Aucune."
    texte = f"""# Rapport de traduction ({lang})

Généré par `python scripts/traduction.py etat`. Ne pas modifier à la main.

| Indicateur | Valeur |
|---|---|
| Clauses traduites | {e["couverture"]} |
| Textes manquants (clauses, pages, données) | {len(e["manquantes"])} |
| Traductions périmées | {len(e["perimees"])} |
| Clauses adaptées à l'international | {len(e["adaptees"])} |

## Traductions périmées

Le français a changé depuis la traduction : adapter l'anglais, puis
`python scripts/traduction.py empreinte <cible>`.

{liste(e["perimees"])}

## Clauses adaptées à l'international

À relire en priorité : l'équivalent international remplace une référence propre à la France.

{liste(e["adaptees"])}

## Textes manquants

{liste(e["manquantes"])}
"""
    out.write_text(texte, encoding="utf-8")
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    parser.add_argument("--lang", default="en", choices=clausier.LANGUES[1:])
    sub.add_parser("etat", help="écrit le rapport de traduction")
    p = sub.add_parser("empreinte", help="met à jour l'empreinte d'un texte traduit")
    p.add_argument("cible", nargs="+")
    args = parser.parse_args()
    if args.cmd == "etat":
        out = ecrire_rapport(lang=args.lang)
        e = etat(args.lang)
        print(f"{e['couverture']} clauses traduites, {len(e['manquantes'])} texte(s) manquant(s), "
              f"{len(e['perimees'])} périmé(s), {len(e['adaptees'])} adaptée(s). Rapport : "
              f"{out.relative_to(clausier.ROOT)}")
        return 0
    for cible in args.cible:
        print("empreinte mise à jour :", mettre_a_jour(cible, args.lang))
    return 0


if __name__ == "__main__":
    sys.exit(main())

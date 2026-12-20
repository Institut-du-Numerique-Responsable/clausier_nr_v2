# -*- coding: utf-8 -*-
"""Valide le référentiel Markdown. Code de sortie 1 en cas d'erreur.

Contrôles :
- en-tête YAML conforme à schemas/clause.schema.json ;
- identifiant unique, cohérent avec le nom du fichier, le dossier, le segment et la phase ;
- segment, sous-segment et section déclarés dans data/segments.yml ;
- rubriques autorisées (data/colonnes.yml), non dupliquées, non vides ;
- titre du corps identique au champ « titre » ;
- appels de note définis, notes définies utilisées ;
- emphases Markdown équilibrées ;
- liens internes des pages vers des clauses existantes ;
- ordre unique au sein d'une section.

Avec --lang en, contrôle la traduction (content/en/, data/en/), voir check_traduction().

Usage : python scripts/validate.py [--lang en]
"""
import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

import fastjsonschema
import yaml

sys.path.insert(0, str(Path(__file__).parent))
import clausier  # noqa: E402

ROOT = clausier.ROOT


def check(lang="fr"):
    if lang != "fr":
        return check_traduction(lang)
    errors, warnings = [], []
    schema = json.loads((ROOT / "schemas/clause.schema.json").read_text(encoding="utf-8"))
    validate_meta = fastjsonschema.compile(schema)
    segs = clausier.segments()
    by_slug = {s["slug"]: s for s in segs["segments"]}
    rubriques = {r["titre"] for r in clausier.load_yaml("colonnes.yml")["rubriques"]}

    clauses = []
    for path in sorted((clausier.CONTENT / "clauses").rglob("*.md")):
        rel = _rel(path)
        try:
            c = clausier.parse_clause(path)
        except Exception as exc:  # fichier illisible : on continue sur les autres
            errors.append(f"{rel}: {exc}")
            continue
        try:
            validate_meta(c.meta)
        except fastjsonschema.JsonSchemaException as exc:
            errors.append(f"{rel}: en-tête invalide : {exc.message}")
            continue
        clauses.append(c)
        e = lambda msg: errors.append(f"{rel}: {msg}")  # noqa: E731
        if path.stem != c.id:
            e(f"le nom du fichier doit être {c.id}.md")
        if path.parent.name != c["segment"]:
            e(f"le fichier doit être rangé dans content/clauses/{c['segment']}/")
        seg = by_slug[c["segment"]]
        sec = next((s for s in seg["sections"] if s["numero"] == c["section"]), None)
        if sec is None:
            e(f"section {c['section']} absente du segment {c['segment']} (data/segments.yml)")
        else:
            if sec["phase"] != c["phase"]:
                e(f"phase {c['phase']} incohérente avec la section {c['section']} ({sec['phase']})")
            if not c.id.startswith(sec["prefixe"] + "-"):
                e(f"l'identifiant d'une clause de la section {c['section']} commence par {sec['prefixe']}-")
        subs = {s["slug"] for s in seg["sous_segments"]}
        if c["sous_segment"] and c["sous_segment"] not in subs:
            e(f"sous-segment inconnu : {c['sous_segment']}")
        if subs and not c["sous_segment"]:
            e(f"sous-segment obligatoire pour le segment {c['segment']}")
        if c.titre_corps != c["titre"]:
            e(f"le titre « # » du corps diffère du champ titre : {c.titre_corps!r}")
        seen = Counter(t for t, _ in c.rubriques)
        for t, n in seen.items():
            if t not in rubriques:
                e(f"rubrique non autorisée : « ## {t} » (voir data/colonnes.yml)")
            if n > 1:
                e(f"rubrique en double : « ## {t} »")
        for t, md in c.rubriques:
            if not md:
                e(f"rubrique vide : « ## {t} » (supprimez-la)")
            for ln, line in enumerate(md.split("\n"), 1):
                stripped = re.sub(r"\[\^[^\]]+\]", "", line)
                if stripped.count("*") % 2:
                    warnings.append(f"{rel}: « {t} » ligne {ln} : emphase * déséquilibrée")
        if not c.rubriques:
            e("aucune rubrique")
        body = "\n".join(md for _, md in c.rubriques)
        calls = set(re.findall(r"\[\^([^\]]+)\]", body))
        for n in calls - set(c.notes):
            e(f"appel de note [^{n}] sans définition")
        for n in set(c.notes) - calls:
            e(f"note [^{n}] définie mais jamais appelée")

    ids = Counter(c.id for c in clauses)
    for i, n in ids.items():
        if n > 1:
            errors.append(f"identifiant en double : {i} ({n} fichiers)")
    pos = Counter((c["section"], c["ordre"]) for c in clauses if c["statut"] != "archivee")
    for (s, o), n in pos.items():
        if n > 1:
            errors.append(f"section {s} : ordre {o} attribué à {n} clauses")
    for c in clauses:
        if c["remplace"] and c["remplace"] not in ids:
            errors.append(f"{c.id}: remplace une clause inconnue : {c['remplace']}")

    # pages : liens vers des clauses et marqueurs de section
    known = set(ids)
    sections = {s["numero"] for seg in segs["segments"] for s in seg["sections"]}
    for path in sorted(clausier.CONTENT.glob("*/*.md")):
        if path.parent.name == "clauses":
            continue
        rel = _rel(path)
        try:
            _, body = clausier.load_page(path)
        except ValueError as exc:
            errors.append(f"{rel}: {exc}")
            continue
        for ref in re.findall(r"\(clause:([A-Z]+-[QE]-\d+)\)", body):
            if ref not in known:
                errors.append(f"{rel}: lien vers une clause inconnue : {ref}")
        for sec in re.findall(r'<!-- clauses section="([^"]+)" -->', body):
            if sec not in sections:
                errors.append(f"{rel}: marqueur de section inconnue : {sec}")
        for anchor in re.findall(r"\]\((#[^)]+)\)", body):
            warnings.append(f"{rel}: ancre interne héritée de l'ODT, sans cible : {anchor}")
    return clauses, errors, warnings


def _rel(path):
    """Chemin affiché dans les messages : relatif au dossier qui contient content/."""
    try:
        return path.relative_to(clausier.CONTENT.parent)
    except ValueError:
        return path


TYPES_PAGES = ("pages", "segments", "site")
YAML_TRADUITS = ("lexique.yml", "segments.yml", "references.yml", "metadata.yml")
NOTE_ADAPTATION = "note_adaptation"


def check_traduction(lang):
    """Contrôle des fichiers traduits. Un texte non traduit n'est pas une erreur.

    Erreurs : en-tête invalide, fichier sans source française, titre « # » différent du
    champ titre, rubrique inconnue, vide ou en double, rubriques qui ne suivent pas celles
    du français, note d'adaptation mal placée ou incohérente avec « adaptation »,
    appels de note différents du français.
    Avertissement : traduction périmée (le français a changé depuis).
    """
    errors, warnings = [], []
    schema = json.loads((ROOT / "schemas/clause-traduction.schema.json").read_text(encoding="utf-8"))
    validate_meta = fastjsonschema.compile(schema)
    champ_en = {r["titre"]: r["champ"] for r in clausier.load_yaml("colonnes.yml", lang)["rubriques"]}
    champ_fr = {r["titre"]: r["champ"] for r in clausier.load_yaml("colonnes.yml")["rubriques"]}
    titre_note = next(t for t, ch in champ_en.items() if ch == NOTE_ADAPTATION)
    base = clausier.CONTENT / lang
    pays = clausier.pays(lang)   # adaptation nationale (data/langues.yml), vide pour l'anglais

    traduites = []
    for path in sorted((base / "clauses").rglob("*.md")):
        rel = _rel(path)
        e = lambda msg: errors.append(f"{rel}: {msg}")  # noqa: E731
        source = clausier.CONTENT / "clauses" / path.parent.name / path.name
        if not source.exists():
            e(f"traduction sans clause française ({path.stem} absent de content/clauses/{path.parent.name}/)")
            continue
        try:
            tr = clausier.parse_clause(path)
            validate_meta(tr.meta)
        except fastjsonschema.JsonSchemaException as exc:
            e(f"en-tête invalide : {exc.message}")
            continue
        except Exception as exc:  # fichier illisible : on continue sur les autres
            e(str(exc))
            continue
        try:
            fr = clausier.parse_clause(source)
        except Exception as exc:
            e(f"clause française illisible ({_rel(source)}) : {exc}")
            continue
        traduites.append(tr.meta["id"])
        if tr.meta["id"] != path.stem:
            e(f"l'identifiant de l'en-tête ({tr.meta['id']}) diffère du nom du fichier")
        if tr.titre_corps != tr.meta["titre"]:
            e(f"le titre « # » du corps diffère du champ titre : {tr.titre_corps!r}")
        titres = [t for t, _ in tr.rubriques]
        for t, n in Counter(titres).items():
            if t not in champ_en:
                e(f"rubrique non autorisée : « ## {t} » (voir data/{lang}/colonnes.yml)")
            if n > 1:
                e(f"rubrique en double : « ## {t} »")
        for t, md in tr.rubriques:
            if not md:
                e(f"rubrique vide : « ## {t} »")
            lignes = md.splitlines()
            for avant, ligne in zip(lignes, lignes[1:]):
                # ligne indentée : suite d'un élément de liste, pas un paragraphe
                if (re.match(r"([-*+] |\d+\. )", ligne) and avant.strip() and not avant[:1].isspace()
                        and not re.match(r"([-*+] |\d+\. )", avant)):
                    e(f"« ## {t} » : liste sans ligne vide après « {avant.strip()[:40]} » (puces affichées en texte)")
                    break
        attendu = [champ_fr.get(t) for t, _ in fr.rubriques]
        obtenu = [champ_en.get(t) for t in titres if t != titre_note]
        if obtenu != attendu:
            e(f"rubriques {obtenu} différentes de celles du français {attendu} (même nombre, même ordre)")
        a_note = titre_note in titres
        if a_note and titres[-1] != titre_note:
            e(f"la rubrique « {titre_note} » doit venir en dernier")
        if tr.meta.get("adaptation") and not a_note:
            e(f"clause adaptée (adaptation: true) sans rubrique « ## {titre_note} »")
        if a_note and not tr.meta.get("adaptation"):
            e(f"rubrique « {titre_note} » présente : ajoutez « adaptation: true » à l'en-tête")
        if a_note and not re.search(r"https?://", dict(tr.rubriques)[titre_note]):
            e(f"rubrique « {titre_note} » sans source : citez au moins une URL officielle")
        champs_pays = [k for k in ("adaptation_pays", "relecture") if k in tr.meta]
        if champs_pays and not pays:
            e(f"{', '.join(champs_pays)} : réservé(s) aux langues à adaptation nationale (data/langues.yml, pays)")
        elif champs_pays and not tr.meta.get("adaptation"):
            e(f"{', '.join(champs_pays)} sans « adaptation: true »")
        if pays and tr.meta.get("adaptation"):
            for e_ in erreurs_pays(tr.meta, dict(tr.rubriques).get(titre_note, ""), pays, lang):
                e(e_)
        body = "\n".join(md for _, md in tr.rubriques)
        appels = set(re.findall(r"\[\^([^\]]+)\]", body))
        if appels != set(fr.notes) or set(tr.notes) != set(fr.notes):
            e(f"appels de note {sorted(appels)} ou notes {sorted(tr.notes)} différents du français "
              f"{sorted(fr.notes)}")
        dates_fr = [m["date"] for m in fr.meta.get("modifications") or []]
        dates_tr = [m["date"] for m in tr.meta.get("modifications") or []]
        if dates_tr and dates_tr != dates_fr:
            e(f"modifications : dates {dates_tr} différentes du journal français {dates_fr} "
              "(même nombre d'entrées, même ordre)")
        if tr.meta["traduction"]["source_sha256"] != clausier.empreinte(source):
            warnings.append(f"{rel}: traduction périmée (la clause française a changé)")

    for kind in TYPES_PAGES:
        for path in sorted((base / kind).glob("*.md")):
            rel = _rel(path)
            source = clausier.CONTENT / kind / path.name
            if not source.exists():
                errors.append(f"{rel}: traduction sans page française (content/{kind}/{path.name})")
                continue
            try:
                meta, _ = clausier.load_page(path)
                sha = ((meta or {}).get("traduction") or {}).get("source_sha256")
            except Exception as exc:
                errors.append(f"{rel}: {exc}")
                continue
            if not sha:
                errors.append(f"{rel}: en-tête sans « traduction: source_sha256 »")
            elif sha != clausier.empreinte(source):
                warnings.append(f"{rel}: traduction périmée (la page française a changé)")

    for name in YAML_TRADUITS:
        try:
            etat = clausier.etat_yaml(name, lang)
            if etat == "perimee":
                warnings.append(f"data/{lang}/{name}: traduction périmée ou sans empreinte")
            if etat != "non_traduite":
                errors += [f"data/{lang}/{name}: {m}" for m in structure_yaml(name, lang)]
        except Exception as exc:
            errors.append(f"data/{lang}/{name}: illisible ou incomplet ({exc!r})")
    return traduites, errors, warnings


def erreurs_pays(meta, note, pays, lang):
    """Clause adaptée d'une langue à adaptation nationale : adaptation_pays et relecture
    présents, pays de la langue seulement, une sous-partie « ### <pays> » par pays."""
    errs = []
    codes = meta.get("adaptation_pays")
    if not codes:
        errs.append(f"clause adaptée sans « adaptation_pays » (pays de {lang} : {', '.join(pays)})")
    if not meta.get("relecture"):
        errs.append("clause adaptée sans « relecture » (a_faire ou relue)")
    hors = [c for c in codes or [] if c not in pays]
    if hors:
        errs.append(f"adaptation_pays : {', '.join(hors)} hors des pays de {lang} ({', '.join(pays)})")
    sous_parties = re.findall(r"^### (.+?)\s*$", note, re.M)
    attendues = [pays[c] for c in pays if c in (codes or [])]
    if [t for t in sous_parties if t in pays.values()] != attendues:
        errs.append("note d'adaptation : sous-parties attendues "
                    + ", ".join(f"« ### {t} »" for t in attendues) + f", trouvées {sous_parties}")
    return errs


METADATA_TRADUISIBLE = {"traduction": None, "titre": None, "date_source": None, "pilotage": None,
                        "licence_contenu": {"url", "mention", "attribution", "nom"}}


def champs_listes(fr, tr, chemin=""):
    """Dans les listes (remplacées en bloc à la fusion), chaque élément traduit garde les clés
    de l'élément français, avec une valeur non vide (les listes vides du français exceptées)."""
    out = []
    if isinstance(fr, dict) and isinstance(tr, dict):
        for k in fr:
            if k in tr:
                out += champs_listes(fr[k], tr[k], f"{chemin}{k}.")
    elif isinstance(fr, list) and isinstance(tr, list):
        for i, (a, b) in enumerate(zip(fr, tr)):
            if isinstance(a, dict):
                if not isinstance(b, dict):
                    out.append(f"{chemin}{i} : élément mal formé")
                    continue
                for k in a.keys() - b.keys():
                    out.append(f"{chemin}{i} : champ « {k} » manquant")
                for k in b.keys() - a.keys():
                    out.append(f"{chemin}{i} : champ « {k} » inconnu du français")
                for k in a.keys() & b.keys():
                    if b[k] in (None, "") or (b[k] == [] and a[k] != []):
                        out.append(f"{chemin}{i} : champ « {k} » vide")
                    else:
                        out += champs_listes(a[k], b[k], f"{chemin}{i}.{k}.")
    return out


def structure_yaml(name, lang):
    """Écarts de structure entre un YAML traduit (fusionné) et le français : identifiants,
    numéros, préfixes et adresses ne se traduisent pas."""
    fr, tr = clausier.load_yaml(name), clausier.load_yaml(name, lang)
    out = []
    if name == "metadata.yml":
        brut = yaml.safe_load((clausier.DATA / lang / name).read_text(encoding="utf-8")) or {}
        for k, v in brut.items():
            if k not in METADATA_TRADUISIBLE:
                out.append(f"clé « {k} » non traduisible (configuration commune : data/{name})")
            elif isinstance(METADATA_TRADUISIBLE[k], set):
                if not isinstance(v, dict):
                    out.append(f"« {k} » doit rester un dictionnaire")
                else:
                    out += [f"clé « {k}.{x} » non traduisible" for x in v if x not in METADATA_TRADUISIBLE[k]]
        lic = tr.get("licence_contenu")
        if not isinstance(lic, dict) or not all(lic.get(x) for x in ("mention", "attribution", "url", "court")):
            out.append("licence_contenu incomplet (mention, attribution, url, court)")
        return out
    out += champs_listes(fr, tr)
    if name == "segments.yml":
        if list(tr["phases"]) != list(fr["phases"]):
            out.append(f"phases {list(tr['phases'])} différentes du français")
        def squelette(segs):
            return [(s["slug"], s["numero"],
                     [(x["numero"], x["phase"], x["prefixe"]) for x in s["sections"]],
                     [x["slug"] for x in s["sous_segments"]]) for s in segs["segments"]]
        for a, b in zip(squelette(tr), squelette(fr)):
            if a != b:
                out.append(f"segment {a[0]} : slug, numero, sections (numero, phase, prefixe) ou "
                           f"sous-segments différents du français ({a} au lieu de {b})")
        if len(tr["segments"]) != len(fr["segments"]):
            out.append("nombre de segments différent du français")
    elif name == "references.yml":
        a = [(r["id"], r["url"]) for r in tr["references"]]
        b = [(r["id"], r["url"]) for r in fr["references"]]
        if a != b:
            out.append("identifiants ou url des références différents du français (adresses inchangées)")
    elif name == "lexique.yml":
        if len(tr["termes"]) != len(fr["termes"]):
            out.append(f"{len(tr['termes'])} termes au lieu de {len(fr['termes'])}")
    return out


def couverture(lang):
    """« n/total » : clauses publiées servies dans la langue, sur le total des clauses publiées."""
    clauses = clausier.published(clausier.load_clauses(lang=lang))
    return f"{sum(1 for c in clauses if c.lang == lang)}/{len(clauses)}"


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--lang", default="fr", choices=clausier.LANGUES)
    args = parser.parse_args()
    clauses, errors, warnings = check(args.lang)
    for w in warnings:
        print("AVERTISSEMENT", w)
    for e in errors:
        print("ERREUR", e)
    if args.lang == "fr":
        statuts = Counter(c["statut"] for c in clauses)
        print(f"{len(clauses)} clauses lues ({dict(statuts)}), "
              f"{len(errors)} erreur(s), {len(warnings)} avertissement(s).")
    else:
        print(f"{couverture(args.lang)} clauses traduites ({args.lang}), "
              f"{len(errors)} erreur(s), {len(warnings)} avertissement(s).")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())

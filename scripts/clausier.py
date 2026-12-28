# -*- coding: utf-8 -*-
"""Chargement du référentiel Markdown : clauses, pages, segments, données.

Module partagé par validate.py, check_integrity.py, build_excel.py et build_site.py.
Il ne dépend que de PyYAML.

Langues : le français est la source (content/, data/). Une traduction vit dans
content/<lang>/ et data/<lang>/, avec la même arborescence. Chaque fichier traduit porte
l'empreinte (SHA-256) du fichier français qu'il traduit : si le français change,
la traduction est « périmée ». Un texte absent de la traduction est servi en français
(état « non_traduite »).
"""
import functools
import hashlib
import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "content"
DATA = ROOT / "data"

LANGUES = ("fr", "en", "nl", "de")   # langues connues ; publiées : langues_site()
ETATS = ("fr", "traduite", "perimee", "non_traduite")

FRONT_RE = re.compile(r"\A---\n(.*?)\n---\n(.*)\Z", re.S)
NOTE_DEF_RE = re.compile(r"^\[\^([^\]]+)\]:\s*(.*)$", re.M)


@dataclass
class Clause:
    path: Path
    meta: dict
    titre_corps: str            # titre « # » du corps
    rubriques: list             # [(titre de rubrique, markdown)]
    notes: dict = field(default_factory=dict)  # appel -> texte
    lang: str = "fr"            # langue du texte servi
    etat: str = "fr"            # voir ETATS
    par_champ: dict = field(default_factory=dict)  # champ de colonnes.yml -> markdown
    source_fr: Path = None      # fichier français traduit (clause anglaise seulement)

    @property
    def id(self):
        return self.meta.get("id")

    def __getitem__(self, key):
        return self.meta.get(key)

    def rubrique(self, titre):
        for t, md in self.rubriques:
            if t == titre:
                return md
        return ""


def split_front(text):
    m = FRONT_RE.match(text)
    if not m:
        raise ValueError("en-tête YAML absent ou mal délimité (---)")
    return yaml.safe_load(m.group(1)) or {}, m.group(2)


def parse_clause(path):
    meta, body = split_front(path.read_text(encoding="utf-8"))
    notes = {m.group(1): m.group(2).strip() for m in NOTE_DEF_RE.finditer(body)}
    body = NOTE_DEF_RE.sub("", body).strip()
    titre, rubriques, cur = "", [], None
    for line in body.split("\n"):
        if line.startswith("# ") and not titre and cur is None:
            titre = line[2:].strip()
        elif line.startswith("## "):
            cur = [line[3:].strip(), []]
            rubriques.append(cur)
        elif cur is not None:
            cur[1].append(line)
        elif line.strip():
            raise ValueError(f"texte hors rubrique : {line[:60]!r}")
    rubriques = [(t, "\n".join(lines).strip()) for t, lines in rubriques]
    return Clause(path, meta, titre, rubriques, notes)


def empreinte(path):
    """SHA-256 d'un fichier texte, fins de ligne normalisées en « \\n »."""
    texte = Path(path).read_bytes().decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")
    return hashlib.sha256(texte.encode("utf-8")).hexdigest()


@functools.lru_cache(maxsize=1)
def _dates_git():
    """Chemin relatif au dépôt -> date ISO du dernier commit qui l'a modifié (un seul appel git)."""
    try:
        out = subprocess.run(["git", "log", "--format=@%cs", "--name-only", "--", "content", "data"],
                             cwd=ROOT, capture_output=True, text=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return {}
    dates, courante = {}, None
    for ligne in out.splitlines():
        if ligne.startswith("@"):
            courante = ligne[1:]
        elif ligne and courante:
            dates.setdefault(ligne, courante)   # git log va du plus récent au plus ancien
    dates.pop(REGLAGES_LANGUES, None)   # réglages : ne datent pas le contenu
    return dates


def date_maj(*chemins):
    """Date ISO de la dernière modification versionnée d'un ou plusieurs fichiers ; sans
    chemin, de tout le contenu (content/, data/). None hors d'un dépôt Git."""
    dates = _dates_git()
    if not chemins:
        return max(dates.values(), default=None)
    rels = []
    for c in map(Path, chemins):
        try:
            rels.append(str(c.resolve().relative_to(ROOT)) if c.is_absolute() else str(c))
        except ValueError:   # fichier hors du dépôt (bac à sable des tests) : pas de date
            continue
    trouvees = [dates[r] for r in rels if r in dates]
    return max(trouvees, default=None)


def _etat_traduction(meta, source):
    sha = ((meta or {}).get("traduction") or {}).get("source_sha256")
    return "traduite" if sha == empreinte(source) else "perimee"


def fusion(base, dessus):
    """Fusion récursive des dictionnaires : dessus l'emporte ; listes et valeurs remplacées."""
    if not isinstance(base, dict) or not isinstance(dessus, dict):
        return dessus
    out = dict(base)
    for k, v in dessus.items():
        out[k] = fusion(base.get(k), v) if k in base else v
    return out


def load_yaml(name, lang="fr"):
    """data/<name>, et pour une langue traduite data/<lang>/<name> fusionné par-dessus.

    Le fichier traduit ne porte que les textes traduits (et sa clé « traduction ») ; la
    configuration (adresses, identifiants, mesure d'audience…) reste celle du français."""
    data = yaml.safe_load((DATA / name).read_text(encoding="utf-8"))
    tr = DATA / lang / name
    if lang != "fr" and tr.exists():
        data = fusion(data, yaml.safe_load(tr.read_text(encoding="utf-8")) or {})
    return data


REGLAGES_LANGUES = "data/langues.yml"


def _langues_yml():
    return yaml.safe_load((DATA / "langues.yml").read_text(encoding="utf-8")) or {}


def langues_site():
    """Langues publiées sur le site (data/langues.yml, « site »), le français en premier."""
    site = tuple(_langues_yml().get("site") or ("fr",))
    if site[0] != "fr":
        raise ValueError(f"data/langues.yml : « fr » doit être la première langue du site, pas {site[0]!r}")
    for lang in site:
        _langue(lang)
        if not (DATA / "i18n" / f"{lang}.yml").exists():
            raise ValueError(f"langue {lang!r} publiée sans libellés : data/i18n/{lang}.yml manquant")
        manquantes = cles_i18n_manquantes(lang)
        if manquantes:
            raise ValueError(f"data/i18n/{lang}.yml : clé(s) manquante(s) {', '.join(manquantes)}")
    return site


def cles_i18n_manquantes(lang):
    """Clés i18n exigées par la chaîne multilingue et absentes de data/i18n/<lang>.yml."""
    cles = ["nom_langue"]
    if lang != "fr":
        cles.append("pdf.fichier")
    if bandeau_travaux(lang) or pays(lang):
        cles += ["bandeau.travaux", "bandeau.retour", "bandeau.relecture", "retours.sujet", "retours.corps"]
    i18n = yaml.safe_load((DATA / "i18n" / f"{lang}.yml").read_text(encoding="utf-8")) or {}

    def present(cle):
        v = i18n
        for part in cle.split("."):
            if not isinstance(v, dict) or part not in v:
                return False
            v = v[part]
        return True
    return [c for c in cles if not present(c)]


def pays(lang):
    """{code: titre de sous-partie} des pays de l'adaptation nationale d'une langue."""
    return dict((_langues_yml().get("pays") or {}).get(lang) or {})


def bandeau_travaux(lang):
    """Vrai si les pages, le classeur et le PDF de la langue portent le bandeau « travaux »."""
    return bool((_langues_yml().get("bandeau_travaux") or {}).get(lang, False))


def etat_yaml(name, lang="en"):
    """État de la traduction de data/<lang>/<name> face à data/<name>."""
    path = DATA / lang / name
    if not path.exists():
        return "non_traduite"
    return _etat_traduction(yaml.safe_load(path.read_text(encoding="utf-8")), DATA / name)


def segments():
    return load_yaml("segments.yml")


def section_order():
    """Ordre de tri des sections, tel que défini dans segments.yml."""
    order = []
    for seg in segments()["segments"]:
        order += [s["numero"] for s in seg["sections"]]
    return {num: i for i, num in enumerate(order)}


def _par_champ(clause):
    champ_of = {r["titre"]: r["champ"] for r in load_yaml("colonnes.yml", clause.lang)["rubriques"]}
    return {champ_of[t]: md for t, md in clause.rubriques if t in champ_of}


def _traduire(fr, lang):
    """Clause servie dans la langue demandée : traduction si elle existe, sinon le français."""
    path = CONTENT / lang / "clauses" / fr.path.parent.name / fr.path.name
    if not path.exists():
        return Clause(fr.path, fr.meta, fr.titre_corps, fr.rubriques, fr.notes,
                      lang="fr", etat="non_traduite")
    tr = parse_clause(path)
    meta = dict(fr.meta)
    meta["titre"] = tr.meta.get("titre") or fr.meta.get("titre")
    meta["adaptation"] = bool(tr.meta.get("adaptation", False))
    meta["adaptation_pays"] = tr.meta.get("adaptation_pays")
    meta["relecture"] = tr.meta.get("relecture")
    meta["traduction"] = tr.meta.get("traduction")
    meta["modifications_traduites"] = tr.meta.get("modifications")
    return Clause(path, meta, tr.titre_corps, tr.rubriques, tr.notes, lang=lang,
                  etat=_etat_traduction(tr.meta, fr.path), source_fr=fr.path)


def _langue(lang):
    if lang not in LANGUES:
        raise ValueError(f"langue inconnue : {lang!r} (attendu : {', '.join(LANGUES)})")


def load_clauses(include_archived=True, lang="fr"):
    _langue(lang)
    clauses = [parse_clause(p) for p in sorted((CONTENT / "clauses").rglob("*.md"))]
    if lang != "fr":
        clauses = [_traduire(c, lang) for c in clauses]
    for c in clauses:
        c.par_champ = _par_champ(c)
    order = section_order()
    clauses.sort(key=lambda c: (order.get(c["section"], 999), c["ordre"] or 0, c.id or ""))
    if not include_archived:
        clauses = [c for c in clauses if c["statut"] != "archivee"]
    return clauses


def load_page(path):
    meta, body = split_front(path.read_text(encoding="utf-8"))
    return meta, body.strip()


def load_page_lang(kind, name, lang="fr"):
    """Page content/<kind>/<name>.md dans la langue demandée : (meta, corps, état).

    kind : « pages », « segments » ou « site ».
    """
    _langue(lang)
    fr = CONTENT / kind / f"{name}.md"
    if lang == "fr":
        return (*load_page(fr), "fr")
    tr = CONTENT / lang / kind / f"{name}.md"
    if not tr.exists():
        return (*load_page(fr), "non_traduite")
    meta, body = load_page(tr)
    return meta, body, _etat_traduction(meta, fr)


def published(clauses):
    """Clauses publiées dans les livrables : validées uniquement."""
    return [c for c in clauses if c["statut"] == "validee"]


def md_to_plain(md, notes=None):
    """Markdown d'une rubrique -> texte brut (Excel, export texte)."""
    s = md
    s = re.sub(r"<sup>([^<]*)</sup>", r"\1", s)
    s = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", lambda m: m.group(1) if m.group(1) == m.group(2)
               else f"{m.group(1)} ({m.group(2)})", s)
    used = re.findall(r"\[\^([^\]]+)\]", s)
    s = re.sub(r"\[\^([^\]]+)\]", r"[\1]", s)
    s = re.sub(r"\*\*\*(.+?)\*\*\*", r"\1", s)
    s = re.sub(r"\*\*(.+?)\*\*", r"\1", s)
    s = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"\1", s)
    s = s.replace("**", "").replace("\\*", "*")   # « \* » : astérisque littéral
    s = re.sub(r"^(\s*)- ", lambda m: m.group(1) + "• ", s, flags=re.M)
    if notes and used:
        s += "\n" + "\n".join(f"[{n}] {notes[n]}" for n in dict.fromkeys(used) if n in notes)
    return s.strip()

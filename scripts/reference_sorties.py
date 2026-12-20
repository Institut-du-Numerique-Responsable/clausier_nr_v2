# -*- coding: utf-8 -*-
"""Capture les sorties du clausier pour un contrôle de non-régression.

Écrit dans <dossier> : site/ (site complet), fr.xlsx, en.xlsx et pdf-en.html (HTML source
du PDF anglais). Deux captures du même état Git se comparent avec diff -r et cmp : les
dates de mise à jour viennent de Git.

Usage : python scripts/reference_sorties.py [--sans-dates] <dossier>
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import build_excel  # noqa: E402
import build_pdf  # noqa: E402
import build_site  # noqa: E402


def capturer(dossier, sans_dates=False):
    """sans_dates : ignore les dates Git, pour comparer deux états du dépôt."""
    if sans_dates:
        import clausier
        clausier._dates_git = lambda: {}
    dossier = Path(dossier)
    dossier.mkdir(parents=True, exist_ok=True)
    build_site.build_all(dossier / "site")
    build_excel.build(dossier / "fr.xlsx")
    build_excel.build(dossier / "en.xlsx", lang="en", force=True)
    html = build_pdf.document(force=True) if "lang" not in build_pdf.document.__code__.co_varnames \
        else build_pdf.document("en", force=True)
    (dossier / "pdf-en.html").write_text(html, encoding="utf-8")
    return dossier


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("dossier")
    ap.add_argument("--sans-dates", action="store_true", help="ignorer les dates Git (comparaison entre commits)")
    a = ap.parse_args(argv)
    print("sorties ->", capturer(a.dossier, a.sans_dates))


if __name__ == "__main__":
    main()

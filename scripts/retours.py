# -*- coding: utf-8 -*-
"""Lien de retour des lecteurs : adresse mailto préremplie (bandeau « travaux en cours »).

Le site est statique : un lien mailto n'héberge rien et ne stocke aucune donnée. Sujet et
corps viennent de data/i18n/<lang>.yml, clé « retours ».
"""
from urllib.parse import quote


def mailto(contact, lang, page, url, i18n, titre=""):
    """mailto:<contact>?subject=…&body=… ; gabarits « retours.sujet » ({code}, {page} : identifiant
    de la clause ou titre de la page, {titre}) et « retours.corps » ({url})."""
    r = i18n["retours"]
    sujet = r["sujet"].format(code=lang.upper(), page=page, titre=titre)
    corps = r["corps"].format(url=url)
    return f"mailto:{contact}?subject={quote(sujet, safe='')}&body={quote(corps, safe='')}"

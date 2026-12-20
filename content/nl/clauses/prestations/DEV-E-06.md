---
id: DEV-E-06
titre: "Inclusie (compatibiliteit met oudere eindapparaten / zwakke connectiviteit)"
traduction:
  source_sha256: '14698c48152c319373fac797e96437ad07f10fb3450e507ddd72a29ac866a811'
  date: '2026-12-20'
---

# Inclusie (compatibiliteit met oudere eindapparaten / zwakke connectiviteit)

## Opmerkingen

Inclusie en technische soberheid: de Opdrachtnemer verbindt zich ertoe een universeel toegankelijke OPLOSSING te ontwerpen, die een vlotte gebruikerservaring garandeert, ongeacht de apparatuur of de kwaliteit van de netwerkverbinding.

- **Compatibiliteit met de apparatuur**: de OPLOSSING moet geoptimaliseerd zijn om op oudere eindapparaten te werken. De Opdrachtnemer moet een opwaartse compatibiliteit garanderen met browsers en besturingssystemen van ten minste vijf (5) jaar oud.
- **Prestaties bij beperkte connectiviteit**: de OPLOSSING moet functioneel en bruikbaar blijven op netwerken met een lage bandbreedte (zoals 3G of onstabiele 4G). De Opdrachtnemer verbindt zich ertoe het gewicht van de pagina's en het aantal serververzoeken tot een minimum te beperken, zodat de weergave in alle omstandigheden snel verloopt.

## Op te leveren resultaten

Om de robuustheid van de oplossing aan te tonen:

- **Technische kadernota**: nauwkeurige bepaling van het beoogde park van eindapparaten en browsers, indien mogelijk gebaseerd op de analyse van het bestaande publiek.
- **Auditrapport over prestaties en compatibiliteit (vóór de livegang)**: testrapport met metingen van de laadtijden onder "throttling" (simulatie van een lage bandbreedte) en tests op oudere browsers.
- **Technische ecodesignspecificaties**: document met de keuzes die zijn gemaakt om het gewicht van de bronnen te verminderen (gecomprimeerde afbeeldingen, lazy loading, minificatie van de code).

## Niveau 1 (Must have)

- **Compatibiliteitsdrempel 90 %**: garantie van goede werking op 90 % van de browsers op de markt die 5 jaar of ouder zijn.
- **Prestaties bij "lage bandbreedte"**: laadtijd onder een bepaalde drempel (bv. < 5 seconden) op een gesimuleerde 3G-verbinding.
- **Geleidelijke degradatie (graceful degradation)**: als een geavanceerde functie niet werkt op een oud eindapparaat, moet de basisdienst toegankelijk en leesbaar blijven.

## Niveau 2 (Nice to have)

- **Offlinemodus**: vermogen van de oplossing om bepaalde gegevens lokaal op te slaan, zodat raadpleging zonder netwerk mogelijk is.
- **Verbintenis tot een gemiddeld paginagewicht van minder dan 1 MB** (zonder video).
- **Compatibiliteit > 7 jaar**: ondersteuning van nog oudere eindapparaten om de levensduur van de apparatuur van de gebruikers zo lang mogelijk te maken.
- Uitvoering van de tests op echte apparaten (oude smartphones/tablets) en niet alleen via emulators.

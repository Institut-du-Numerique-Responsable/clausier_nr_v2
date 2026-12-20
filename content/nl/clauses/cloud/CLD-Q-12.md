---
id: CLD-Q-12
titre: "Levenscyclus van de gegevens"
traduction:
  source_sha256: '94b570f69221c5f5f05a8a38fe2f66fe951c1917278c49915082789102a711ee'
  date: '2026-12-20'
---

# Levenscyclus van de gegevens

## Vereiste

- Een einddatum voor de levensduur van de gegevens vastleggen
- Tools aanbieden om de gegevensvolumes te minimaliseren

## Vragen

De Opdrachtnemer verbindt zich ertoe de principes van datasoberheid vanaf de ontwerpfase van de OPLOSSING te integreren.

- **Levenscyclus**: de Opdrachtnemer moet voor elke categorie verwerkte gegevens een beperkte bewaartermijn vastleggen, met een mechanisme voor automatische verwijdering (purge) of gecomprimeerde archivering aan het einde van de levensduur.
- **Optimalisatie van de volumes**: de Opdrachtnemer stelt de Klant functies en beheertools ter beschikking om de opgeslagen gegevensvolumes te monitoren en actief te verminderen (deduplicatie, compressie, ondersteunde verwijdering).

## Niveau 1 (Must have)

- Manuele of automatische instelling van vervaldatums per map of bestandstype.
- Gebruik van gecomprimeerde bestandsformaten en standaard deduplicatiealgoritmen
- Levering van een globale indicator van het opgeslagen volume.

Beperking van het aantal bewaarde versies (beredeneerd versiebeheer).

## Niveau 2 (Nice to have)

- Intelligente automatische verwijdering met voorafgaande waarschuwingen en een bijbehorend verslag over de bespaarde opslag.
- Deduplicatie aan de bron en dynamische optimalisatie van de databanken (sharding, ecologisch ontworpen indexering).
- Driemaandelijkse analyse van "dode" gegevens en aanbevelingen om op te schonen.

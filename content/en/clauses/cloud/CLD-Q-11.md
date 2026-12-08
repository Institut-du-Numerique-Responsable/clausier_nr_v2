---
id: CLD-Q-11
titre: "Ecodesign"
adaptation: true
traduction:
  source_sha256: '5f6b322c9b9930d3ad679781dad666d0b0af7b6040b31b50b1765913568a06bf'
  date: '2026-12-08'
---

# Ecodesign

## Requirement

Number of RGESN rules or other international framework

## Questions

The Contractor undertakes to design, develop and operate the digital services covered by the Contract in accordance with the principles of digital sufficiency.
This commitment is based on:

- ***Compliance with frameworks***: priority application of the ***RGESN*** (French general policy framework for the ecodesign of digital services) or, failing that, of ***GR491***.
- **Continuity of the approach**: for managed services, the Contractor must demonstrate that the ecodesign choices are maintained and optimised throughout the operating phase (corrective maintenance and enhancements).

## Level 1 (Must have)

- Strict application of the 78 priority criteria of the RGESN
- Implementation of automated performance tests to prevent regressions in page/request weight.

## Level 2 (Nice to have)

- Application of all the criteria of the RGESN (v2) with a compliance rate > 85%.
- Real-time monitoring of server energy consumption and a simplified Life Cycle Assessment (LCA) of the service.
- Application of the AFNOR SPEC Frugal AI to any integrated AI algorithm

## Adaptation note

The RGESN is the French general policy framework for the ecodesign of digital services, published by Arcep and Arcom, with an official English version (https://www.arcep.fr/uploads/tx_gspublication/general_policy_framework_for_the_ecodesign_of_digital_services_version_2024.pdf). The French text already allows another international framework: the W3C Web Sustainability Guidelines (https://www.w3.org/TR/web-sustainability-guidelines/), a draft W3C group note and not a standard, are an example. The AFNOR SPEC Frugal AI is AFNOR Spec 2314, a French reference document for voluntary use (not a standard, though it may later serve as the basis for one) for measuring and reducing the environmental impact of AI (https://www.afnor.org/en/news/referential-for-measuring-and-reducing-environmental-impact-of-ia), with no international equivalent yet. The French text asks at level 1 for the "78 priority criteria" of the RGESN; the 2024 version has 78 criteria in total, 30 of which are "Top priority". The translation keeps the French wording without deciding.

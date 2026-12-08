---
id: CLD-Q-12
titre: "Data Life Cycle"
traduction:
  source_sha256: '94b570f69221c5f5f05a8a38fe2f66fe951c1917278c49915082789102a711ee'
  date: '2026-12-08'
---

# Data Life Cycle

## Requirement

- Define an end-of-life date for data
- Provide tools to minimise data volumes

## Questions

The Contractor undertakes to integrate the principles of data sufficiency from the design phase of the SOLUTION.

- **Life cycle**: for each category of data processed, the Contractor must define a limited retention period and a mechanism for automatic purging or compressed archiving at end of life.
- **Volume optimisation**: the Contractor provides the Customer with features and administration tools to monitor and actively reduce the volumes of data stored (deduplication, compression, assisted deletion).

## Level 1 (Must have)

- Manual or automatic setting of expiry dates by folder or file type.
- Use of compressed file formats and standard deduplication algorithms
- Provision of an overall indicator of the volume stored.
Limitation of the number of saved versions (controlled versioning).

## Level 2 (Nice to have)

- Smart automatic purging with prior alerts and an associated storage savings report.
- Source deduplication and dynamic database optimisation (sharding, ecodesigned indexing).
- Quarterly analysis of "dead" data and clean-up recommendations.

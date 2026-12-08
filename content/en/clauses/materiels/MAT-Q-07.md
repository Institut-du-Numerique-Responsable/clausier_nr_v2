---
id: MAT-Q-07
titre: "Energy performance - Energy efficiency"
traduction:
  source_sha256: '2c3b8b6864d50dc243972ef82e0fa3f649a57ec0a23786f6ebb7e1d1b066170d'
  date: '2026-12-08'
---

# Energy performance - Energy efficiency

## Comments

Data centre equipment

## Questions

- For each type of equipment used (servers, storage, network), can you provide a detailed electricity consumption matrix covering the following three states: Full load (100%), Nominal load (50%) and Standby mode (Idle/Standby)?
- What is the ratio between standby consumption and maximum load consumption for your equipment? How does this ratio compare with state-of-the-art standards (e.g. European Code of Conduct on Data Centre Energy Efficiency)?
- What 80 PLUS certification level do the power supply units (PSU) used in your servers reach? (Note: the Titanium level is the target of excellence here.)
- What is your equipment renewal policy? How do you guarantee that the processors (CPU) used offer the best Performance/Watt ratio available at the time of the production release?
- Which Power Management features are natively enabled on your infrastructure to reduce consumption during periods of low demand?
- Do you have orchestration tools for automatically powering off or putting into deep sleep the compute nodes that are not in use (tackling "zombie servers")? If so, describe how they work.

## Level 1 (Must have)

- Mandatory provision of full load / standby consumption values for each piece of equipment.
- 80 PLUS Bronze certification or equivalent at a minimum for all data centre equipment.
- Native energy management features (automatic standby of components not in use).

## Level 2 (Nice to have)

- Power supplies certified 80 PLUS PLATINUM or TITANIUM, or equivalent (efficiency > 94%).
- Use of latest-generation processors with a performance/watt ratio 20% higher than the previous generation.
- Commitment to standby consumption not exceeding 10% of full load consumption.
- Equipment designed to operate at higher ambient temperatures (reducing the data centre's need for air conditioning).

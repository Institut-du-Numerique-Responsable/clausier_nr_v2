---
id: DEV-E-06
titre: "Inclusion (compatibility with older devices / low connectivity)"
traduction:
  source_sha256: '14698c48152c319373fac797e96437ad07f10fb3450e507ddd72a29ac866a811'
  date: '2026-12-08'
---

# Inclusion (compatibility with older devices / low connectivity)

## Comments

Inclusion and Technical Sufficiency: the Contractor undertakes to design a universally accessible SOLUTION, guaranteeing a smooth user experience whatever the equipment or the quality of the network connection.

- **Hardware Compatibility**: the SOLUTION must be optimised to run on older devices. The Contractor must guarantee upward compatibility with browsers and operating systems at least five (5) years old.
- **Performance with degraded connectivity**: the SOLUTION must remain functional and usable on low-bandwidth networks (such as 3G or unstable 4G). The Contractor undertakes to minimise page weight and the number of server requests to allow fast display in all circumstances.

## Deliverables

To demonstrate the robustness of the solution:

- **Technical scoping note**: precise definition of the target range of devices and browsers, based where possible on an analysis of the existing audience.
- **Performance and Compatibility Audit Report (Before production release)**: test report including load time measurements under "Throttling" conditions (low-bandwidth simulation) and tests on older browsers.
- **Technical ecodesign specifications**: document listing the choices made to reduce the weight of resources (compressed images, lazy-loading, code minification).

## Level 1 (Must have)

- **90% compatibility threshold**: guarantee of correct operation on 90% of the browsers on the market that are 5 years old or more.
- **"Low Bandwidth" performance**: load time below a defined threshold (e.g. < 5 seconds) on a simulated 3G connection.
- **Graceful degradation**: if an advanced feature does not work on an old device, the basic service must remain accessible and readable.

## Level 2 (Nice to have)

- **Offline Mode**: ability of the solution to store some data locally to allow consultation without a network.
- **Commitment to an average page weight below 1 MB** (excluding video).
- **Compatibility > 7 years**: support for even older devices to maximise the lifetime of users' equipment.
- Tests carried out on real devices (old smartphones/tablets) and not only with emulators.

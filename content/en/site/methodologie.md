---
titre: "Methodology"
description: "Where the texts come from and how they are kept up to date."
traduction:
  source_sha256: 'e339d5461fa3187d879a10f1baf81b35ecf11a602826a8e6162fff33734a51f4'
  date: '2026-12-08'
---

## A single source

The INR keeps the text of the clauses in Markdown files, one per clause, in the project repository. Scripts generate the website, the Excel workbook and the exports from them. To change a deliverable, you edit the source file and run the generation again.

## Conversion of the V2 document

A script converted the Clausier Numérique Responsable V2 (August 2026, 44 pages) into Markdown, without rewriting a single line. It keeps bold, italics, lists, notes and links. Each clause states its section, its table and its page in the V2 PDF, which is authoritative.

A check compares each clause with the V2, section by section, then looks for its text in the PDF. It also checks the conversion of the text outside the tables. Result of the conversion: 102 clauses out of 102 identical to the V2. Since then, two clauses and one paragraph have been corrected; each keeps a record of the V2 text in its change log.

Paul Saulnier's preparation workbook provided the column model, the classification by segment, sub-segment and phase, and the glossary. The audit lists the differences between this workbook and the V2; the committee decides on them, and the text of the clauses remains that of the V2 in the meantime.

## English version

The English version translates and adapts the V2 for an international audience. Each English text keeps the fingerprint of the French text it comes from: when the French changes, the translation shows as out of date until it is updated. A reference specific to France gives way to its international equivalent, with the French reference still cited for France; a sourced adaptation note explains it below the clause. The French version prevails.

## Changes

To change a clause, you submit a public proposal; the maintainers appointed by the INR review and approve it. Each changed clause keeps a record of its changes since the V2. See [Contribute](../contribuer/) and the [version history](../versions/).

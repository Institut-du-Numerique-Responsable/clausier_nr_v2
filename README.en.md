<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/Institut-du-Numerique-Responsable/.github/main/profile/assets/inr-logo-horizontal-blanc.svg">
    <img src="https://raw.githubusercontent.com/Institut-du-Numerique-Responsable/.github/main/profile/assets/inr-logo-horizontal-couleur.svg" alt="Institut du Numérique Responsable" width="300">
  </picture>
</p>

🇫🇷 [Lire en français](README.md)

# Sustainable IT Procurement Clause Book (Clausier Numérique Responsable)

Do you buy hardware, cloud, software, services or AI? The clause book gives you
sustainable IT clauses ready to paste into your calls for tenders: questionnaires to assess
bidders (RFI/RFP) and requirements for the specifications (contract terms, CCAP, and
technical specifications, CCTP), each at two levels, *Must have* and *Nice to have*.

The French Tech Corporate Community (FTCC) and the Institut du Numérique Responsable (INR)
coordinate the clause book. It contains 102 clauses, divided into six procurement segments.
Version 2.0 (August 2026) set the text; version 2.1 (December 2026) adds the English
version, the page of cited references and three corrections to the French text;
version 2.2 (December 2026) adds a Dutch version for Belgium, under review.

*English: the **Sustainable IT Procurement Clause Book** is the English version of this
clause book, at https://clausier.institutnr.org/en/. The French version prevails.*

## Access the clause book

| | Link |
|---|---|
| Official page | https://institutnr.org/clausier-numerique-ecoresponsable |
| PDF document (V2, 44 pages, authoritative version, in French) | [clausier-numerique-responsable-v2.pdf](https://institutnr.org/wp-content/uploads/2026/09/clausier-numerique-responsable-v2.pdf) |
| Excel workbook (catalogue, selection, chosen clauses) | INR members only: [member area](https://members.isit-europe.org/espace-membre/membres-ressources-inr#ressources-inr-nouveautes) |
| Word document (one table per clause, to copy into specifications) | INR members only: [member area](https://members.isit-europe.org/espace-membre/membres-ressources-inr#ressources-inr-nouveautes) |
| Consultation website (search, selection, exports) | https://clausier.institutnr.org/ |
| Documents cited by the clause book | https://clausier.institutnr.org/references/ |
| Clauses as text | folder [`content/clauses/`](content/clauses/) |

| English version | Link |
|---|---|
| Website | https://clausier.institutnr.org/en/ |
| PDF (61 pages, tagged) | [sustainable-it-procurement-clause-book-v2.pdf](https://github.com/Institut-du-Numerique-Responsable/clausier_nr_v2/releases/latest/download/sustainable-it-procurement-clause-book-v2.pdf) |
| Excel workbook and Word document | INR members only: [member area](https://members.isit-europe.org/espace-membre/membres-ressources-inr#ressources-inr-nouveautes) |
| Clauses as text | folder [`content/en/clauses/`](content/en/clauses/) |

## How a clause book works

The clause book works as a **library of pre-drafted clauses**. You **take what you find
useful** and build it into your procurement process:

- in a **call for tenders** or a **sourcing** exercise, to question the market;
- in an **RFI or RFP**, with the bidder assessment questionnaires;
- in the **specifications** (CCAP, CCTP) or the **contract**, with the requirements you
  monitor during performance;
- in an amendment, a service agreement or an internal procurement policy.

You can use a clause as it stands or **adjust it to your context**: scope of the purchase,
market maturity, public procurement rules, CSR strategy, weight of each criterion. A
company, a local authority and a government department will not use it in the same way. The
two levels help you set your ambition: the *Must have* level sets the baseline, the
*Nice to have* level rewards the most advanced bids.

The CC BY 4.0 licence allows you to reuse, modify and incorporate the clauses, including in
a commercial setting, provided you cite the source.

## The repository

The repository holds the text of the clauses in **Markdown, one file per clause**. Scripts
turn it into the Excel workbook, the Word document, the website and the translated PDFs: to
correct a clause, you edit its Markdown file, and the next build updates these deliverables.

```
content/clauses/*.md     ──►  scripts/  ──►  dist/excel/   Excel workbooks (French, English, Dutch)
content/en/clauses/*.md              ├──►  dist/word/    Word documents (same languages)
content/nl/clauses/*.md              ├──►  dist/site/    static website, /en/ and /nl/
     (sources)                       └──►  dist/pdf/     English and Dutch PDFs
```

The French PDF remains the original V2 document, which prevails. The published file
(`sources/diffusion/`) differs only in its licence notice, CC BY 4.0. The English version follows
the French: each English file keeps the hash of the French text it translates, and
the checks flag a translation that is out of date. See [docs/traduction.md](docs/traduction.md).

## Getting started

Requirements: Python 3.10 or later. For the English PDF: Pango (WeasyPrint). Optional:
poppler (`pdftotext`) and LibreOffice for two checks, Node.js for the test of the website
script.

```sh
make install     # .venv environment and dependencies
make validate    # check the Markdown files
make test        # all tests
make build       # validation, Excel workbook, website
make serve       # website at http://127.0.0.1:8000/
```

| Command | Effect |
|---|---|
| `make validate` | Header schema, identifiers, headings, notes, lists, internal links |
| `make validate-en` | English translation: headers, headings aligned with the French, adaptation notes |
| `make traduction` | Translation status; writes `docs/audit/rapport-traduction.md` |
| `make integrity` | Compares the Markdown with the V2 document; writes `docs/audit/rapport-integrite.md` |
| `make excel` | `dist/excel/Clausier-Numerique-Responsable-V2.xlsx` |
| `make excel-en` | `dist/excel/Sustainable-IT-Procurement-Clause-Book-V2.xlsx` (requires a complete translation) |
| `make word`, `make word-en` | `dist/word/`, Word document to copy into specifications (same name as the workbook, `.docx`) |
| `make pdf-en` | `dist/pdf/sustainable-it-procurement-clause-book-v2.pdf` (requires a complete translation) |
| `make site` | `dist/site/`, French and English |
| `make test` | Tests of documents, workbooks, website, PDF, translation and cited references |
| `make deploy` | Publishes the website on the INR's OVH hosting, then runs `make indexnow` |

## Organisation

| Folder | Content |
|---|---|
| `content/clauses/<segment>/<ID>.md` | One clause per file: YAML header, V2 headings |
| `content/segments/` | Introductions and definitions for each segment (V2 text) |
| `content/pages/` | V2 pages other than clauses: challenges, approach, how to read, acknowledgements… |
| `content/site/` | Pages specific to the website: user guide, methodology, contributing, legal notice |
| `content/en/` | English version, same tree as `content/` |
| `data/` | Segments and phases, allowed headings, glossary, references, metadata, cited references |
| `data/en/` | English data and translation glossary |
| `data/i18n/` | Labels for the website, workbooks and PDF (`fr.yml`, `en.yml`) |
| `schemas/` | JSON schemas for the header of a clause, French and English |
| `scripts/` | Validation, integrity, translation, generation of Excel, Word, website and PDF, deployment |
| `site/assets/` | Website style sheet and script |
| `sources/` | Frozen original documents, published French PDF (`diffusion/`) and hashes (`manifest.yml`) |
| `tests/` | Tests (`unittest`, no test dependency) |
| `docs/` | Architecture, document model, translation, maintenance, publication, visual style guide, audit |

## A clause

```markdown
---
id: CLD-Q-01
titre: PUE
segment: cloud
sous_segment: null
phase: questionnaire
section: '3.2'
ordre: 1
statut: validee
version: '2.0'
source: {document: clausier-numerique-responsable-v2.odt, section: '3.2', page_pdf: 20, …}
---

# PUE

## Exigence
…
## Niveau 1 (Must have)
…
```

See [docs/modele-documentaire.md](docs/modele-documentaire.md) for details.

## Publication

The clause book page on institutnr.org links to the website, the PDFs and this repository.
Each GitHub Release attaches the French PDF, the English PDF and the website archive under
fixed names. INR members download the Excel workbooks, French and English, from the member
area: see
[docs/publication.md](docs/publication.md).

## Contributing

To report an error or propose a correction or a clause, see
[CONTRIBUTING.md](CONTRIBUTING.md). You need no knowledge of Git to open a report. The
maintainers appointed by the INR approve the changes
([GOVERNANCE.md](GOVERNANCE.md)).

## Credits

**Paul Saulnier** — Initial contribution to structuring and preparing the Excel workbook of
the Clausier Numérique Responsable V2. Full list: [CONTRIBUTORS.md](CONTRIBUTORS.md).

## Licence

Content under **CC BY 4.0**: you may freely reuse and modify it, including commercially,
provided you cite the source (“Clausier Numérique Responsable, Institut du Numérique
Responsable (INR) et French Tech Corporate Community (FTCC), licence CC BY 4.0”) and
indicate your changes. Licence for the code to be chosen. Details: [LICENSE.md](LICENSE.md).

Official page: https://institutnr.org/clausier-numerique-ecoresponsable

Contact: `contact@institutnr.org`

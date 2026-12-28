# Commandes du projet. Prérequis : Python 3.10+, Pango (PDF traduits : brew install pango) ; poppler (pdftotext) et LibreOffice
# sont facultatifs (contrôle d'intégrité face au PDF, test de recalcul du classeur).
PY ?= .venv/bin/python

.PHONY: install validate traduction integrity excel word site build test serve visuels deploy-essai deploy indexnow clean
# Langues traduites (data/langues.yml, docs/traduction.md) : remplacer % par en, nl ou de.

install:            ## crée l'environnement Python et installe les dépendances
	python3 -m venv .venv
	$(PY) -m pip install -r requirements.txt

validate:           ## vérifie les fichiers Markdown (schéma, identifiants, rubriques, notes)
	$(PY) scripts/validate.py

validate-%:         ## vérifie une traduction : make validate-en (content/<lang>/, data/<lang>/)
	$(PY) scripts/validate.py --lang $*

traduction:         ## état de la traduction anglaise : écrit docs/audit/rapport-traduction.md
	$(PY) scripts/traduction.py etat

traduction-%:       ## état d'une traduction : make traduction-nl (docs/audit/rapport-traduction-<lang>.md)
	$(PY) scripts/traduction.py --lang $* etat

integrity:          ## compare le Markdown au document V2 et écrit docs/audit/rapport-integrite.md
	$(PY) scripts/check_integrity.py

excel:              ## génère dist/excel/Clausier-Numerique-Responsable-V2.xlsx
	$(PY) scripts/build_excel.py

excel-%:            ## classeur d'une langue : make excel-en (refusé tant que la traduction est incomplète)
	$(PY) scripts/build_excel.py --lang $*

word:               ## génère dist/word/Clausier-Numerique-Responsable-V2.docx (adhérents)
	$(PY) scripts/build_word.py

word-%:             ## document Word d'une langue : make word-en (refusé tant que la traduction est incomplète)
	$(PY) scripts/build_word.py --lang $*

pdf-%:              ## PDF d'une langue : make pdf-en (refusé tant que la traduction est incomplète)
	$(PY) scripts/build_pdf.py --lang $*

site: excel         ## génère le site dans dist/site/
	$(PY) scripts/build_site.py

build: validate site ## valide puis génère tous les livrables

test:               ## lance tous les tests
	$(PY) -m unittest discover -s tests -v

serve: site         ## sert le site sur http://127.0.0.1:8000/
	cd dist/site && python3 -m http.server 8000 --bind 127.0.0.1

visuels: build      ## visuels de présentation dans dist/visuels/ (requirements-visuels.txt)
	$(PY) scripts/build_visuels.py

deploy-essai: build  ## montre ce que le déploiement OVH enverrait (aucune modification)
	sh scripts/deploy_ovh.sh

deploy: build test  ## publie dist/site sur ovh-cluster127 (après validation)
	sh scripts/deploy_ovh.sh --appliquer

indexnow:           ## signale les URL du site en ligne à Bing et aux moteurs IndexNow
	$(PY) scripts/indexnow.py --envoyer

clean:              ## supprime les livrables générés
	rm -rf dist build

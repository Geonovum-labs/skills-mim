# mim-combi — leesmij voor beheerders

Samenvoeging van twee MIM-skills, gemaakt om naast beide te testen en te vergelijken. Agents beginnen bij `SKILL.md`; dit bestand is voor wie de skill bijhoudt.

- Versie: 0.1.0, status **concept** (25 november 2026).
- Eigenaar: Mats Braster (Geonovum).
- Bronnen van de samenvoeging:
  - **mim-kennis 0.1.0** (23 november 2026): kennisbank over MIM 1.2 met gegevens en `scripts/mim.py`. Zelfde bestanden als in `../mim-kennis/`; `tools/mim/check_kennisbank.py` bewaakt dat ze gelijk blijven.
  - **geonovum-mim-interpret en mim-core** uit Geonovum-labs/skills-mim (30 oktober 2026, aangevuld tot 20 november 2026): leesregels, werkwijze voor datavragen, formaten, sjablonen, scripts, BAG-voorbeeld en evaluatievragen. Vertaald naar het Nederlands, gecontroleerd tegen MIM 1.2 en ingepast.
- Uitgangspunten en voortgang: Claude-project "MIM kennis skills" en het logboek (Claude Doc).

## Opbouw

```
mim-combi/
├── SKILL.md                     grondregels, routekeuze A (kennisvraag) / B (datavraag), sjablonen
├── modelelementen/ onderwerpen/ onderscheidingen/ uitdrukkingen/
├── metagegevens.md versies.md bekende-onduidelijkheden.md woordenlijst.md
├── data/ assets/                paragraafindex, gegevens, mim.ttl             (route A, uit mim-kennis)
├── modellen-lezen/              leesregels, datavragen, model-vinden, formaten, buiten-mim  (route B)
├── sjablonen/                   lege JSON-sjablonen voor een nieuw model     (route B)
├── voorbeelden/bag/             PDOK BAG pand → IMBAG 2018                   (route B)
├── evaluatie/                   algemene evaluatievragen voor datavragen     (route B)
└── scripts/                     mim.py + mim_bron.py (route A), mim_data.py (route B)
```

De volledige MIM-tekst zit niet in de skill. `scripts/mim_bron.py` haalt een hoofdstuk op uit de markdown in Geonovum/MIM-Werkomgeving, vastgepind op commit `3130c277ec` (de vastgestelde versie van 13 juni 2024), als `mim.py paragraaf` erom vraagt. Zie `../mim-kennis/LEESMIJ.md`.

## Wat er bij het samenvoegen is gebeurd

| Onderdeel skills-mim | In mim-combi | Wijziging |
|---|---|---|
| `mim-interpret/SKILL.md` | `SKILL.md` route B, `modellen-lezen/datavragen.md` | Nederlands; samengevoegd met de grondregels van mim-kennis |
| `mim-core/references/reading-rules.md` | `modellen-lezen/leesregels.md` | Hernummerd tot LR1–LR18; citaten met paragraaf toegevoegd en door `check_citaten.py` gecontroleerd; beweringen die niet uit MIM komen gelabeld |
| `mim-core/references/mim-core.md` | grotendeels al in de kennisbank; rest in `modellen-lezen/leesregels.md` en `modellen-lezen/model-vinden.md` | Geen apart bestand |
| `mim-core/references/known-ambiguities.md` | `bekende-onduidelijkheden.md` (I1–I19, uit mim-kennis) | Ruimere set; lezingen voor modellen lezen in `modellen-lezen/leesregels.md`, laatste paragraaf |
| `mim-core/references/fetch.md` | `modellen-lezen/model-vinden.md` | Nederlands; catalogusgegevens niet opnieuw gecontroleerd |
| references/model-catalog.md, field-mapping-format.md, element-summary-format.md | `modellen-lezen/modelcatalogus.md`, `modellen-lezen/veldkoppeling.md`, `modellen-lezen/elementsamenvatting.md` | Nederlands |
| references/interpretation-rules.md, conflicts.md | `modellen-lezen/datavragen.md`, `modellen-lezen/buiten-mim.md` | Nederlands |
| `mim_core.py` + `mim_interpret.py` | `scripts/mim_data.py` | Eén script met Nederlandse opdrachten (`catalogus`, `koppel`, `samenvatting`, `waardelijst`, `rdf-labels`); exitcode 1 + "NIET GEVONDEN" zoals `mim.py`; Python 3.8+ |
| sjablonen en BAG-voorbeeld | `sjablonen/`, `voorbeelden/bag/` | Proza Nederlands; **JSON-sleutels en koppeltypen Engels gelaten**, zodat bestanden van skills-mim uitwisselbaar blijven |
| `evals/` + `examples/bag/evals.json` | `evaluatie/`, `voorbeelden/bag/evaluatie.json` | Alleen `about` en `conclusion` vertaald; `must`/`must_not` ongewijzigd voor een eerlijke vergelijking |
| `docs/`, `mim-implement/`, plugin-manifests, `publiccode.yml` | niet overgenomen | Ontwerpgeschiedenis en stub, geen skillinhoud |

## Controleren en testen

Vanuit de root van de repo; de controles in `tools/mim/` gelden voor mim-kennis en mim-combi samen:

```bash
python3 tools/mim/check_citaten.py      # citaten woordelijk in de bron, §-verwijzingen, index (netwerk of cache nodig)
python3 tools/mim/check_data.py         # metagegevens.json tegen de tabellen in de bron (netwerk of cache nodig)
python3 tools/mim/check_kennisbank.py   # frontmatter, links, tabellen, woordenlijst, about-velden, modelcatalogi, gedeelde bestanden gelijk
```

De rooktests voor `mim_data.py` (`beheer/test_scripts.py`) staan nog niet in deze repo.

## Data en gegenereerde tabellen

Geen bouwscripts nodig: de data in `data/` is gedeeld met mim-kennis en wordt daar beschreven (`../mim-kennis/LEESMIJ.md`). Pas gedeelde bestanden in beide skills aan; `check_kennisbank.py` meldt het als ze uit elkaar lopen.

## Licenties

- MIM-tekst (alle citaten): CC BY 4.0, © Geonovum.
- `assets/mim.ttl` en `assets/mim-shapes.ttl`: uit Geonovum/MIM-Werkomgeving.
- IMBAG-voorbeeld: parafrases van de IMBAG Catalogus 2018 (CC BY-ND 3.0 NL).
- Eigen tekst en scripts: EUPL-1.2 (voorstel; skills-mim gebruikt EUPL-1.2).

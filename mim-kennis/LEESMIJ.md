# mim-kennis — leesmij voor beheerders

Kennisbank over MIM 1.2 (vastgestelde versie 13 juni 2024), verpakt als Claude-skill. Agents beginnen bij `SKILL.md`; dit bestand is voor wie de kennisbank bijhoudt.

- Versie: 0.1.0, status **concept** (23 november 2026). Doelversie volgens U23: `mim-kennis 1.0 (MIM 1.2)`.
- Eigenaar: Mats Braster (Geonovum).
- Uitgangspunten, besluiten en voortgang: in het Claude-project "MIM kennis skills" (projectdocumenten uitgangspunten.md en overdracht.md) en het logboek (Claude Doc).

## Opbouw

```
mim-kennis/
├── SKILL.md                     instructies voor de agent (grondregels, leesroute, antwoordsjabloon)
├── modelelementen/   (26)       één bestand per MIM-metaclass
├── metagegevens.md              betekenis, waardebereik, defaults; definities per metagegeven
├── onderwerpen/      (11)       beschouwingsniveaus, historie, keuze, waardelijsten, naamgeving, …
├── onderscheidingen/ (7)        X of Y: vergelijkingen en beslisvragen
├── uitdrukkingen/               uml.md, linked-data.md
├── versies.md                   MIM 1.1.1 → 1.2
├── bekende-onduidelijkheden.md  I1–I19 en redactionele fouten, met voorlopige lezing
├── woordenlijst.md              gegenereerd uit data/woordenlijst.json
├── data/                        paragrafen (index, zonder tekst), elementen, metagegevens (json + csv), waardebereik, woordenlijst
├── scripts/                     mim.py (opzoeken), mim_bron.py (MIM-tekst op afroep uit de vastgepinde bron)
├── assets/                      mim.ttl, mim-shapes.ttl (uit de werkbron)

../tools/mim/             controles voor beheerders, niet in de skill
├── check_citaten.py             citaten en §-verwijzingen tegen de bron; schrijft data/paragrafen.json
├── check_data.py                data/metagegevens.json tegen de tabellen in MIM §3.2 en §4.3
└── check_kennisbank.py          frontmatter, links, gegenereerde tabellen, woordenlijst, about-velden, lengte SKILL.md
```

## De MIM-tekst zit niet in de skill

De bron is de markdown in [Geonovum/MIM-Werkomgeving](https://github.com/Geonovum/MIM-Werkomgeving), vastgepind op commit `3130c277ec` ("Create DEF-mim-20240613.html", 13 juni 2024). Er is geen tag voor 1.2. Op deze commit zijn alle bronbestanden voor het laatst gewijzigd op of vóór 13 juni 2024, en alle 373 paragraafnummers, titels en ankers en alle 309 citaten kloppen met de gepubliceerde versie. Gebruik niet `master`: `MetamodelLD.md` is daar in juni 2025 nog gewijzigd.

`scripts/mim_bron.py` haalt een hoofdstuk op als dat nodig is, nummert de koppen zoals ReSpec dat doet (zelfde nummers, titels en ankers als de gepubliceerde versie, voor alle 373 paragrafen) en bewaart het in `~/.cache/mim-kennis/<commit>` (of `$MIM_BRON_CACHE`). Zonder netwerk en zonder cache geeft `mim.py paragraaf` exitcode 3 met de URL van de paragraaf.

Waarom: de citaten in de kennisbestanden zijn de waarde; de volledige tekst diende vooral om die te controleren. Dat gebeurt nu in de controles, tegen de bron zelf.

## Controleren

Vanuit de root van de repo. De controles gelden ook voor `mim-combi`, dat dezelfde kennisbank bevat; `check_kennisbank.py` meldt het als gedeelde bestanden uit elkaar lopen. Geef een skillnaam mee om er één te controleren.

```bash
python3 tools/mim/check_citaten.py      # citaten woordelijk in de bron, §-verwijzingen, index (netwerk of cache nodig)
python3 tools/mim/check_data.py         # metagegevens.json tegen de tabellen in de bron (netwerk of cache nodig)
python3 tools/mim/check_kennisbank.py   # frontmatter, links, gegenereerde tabellen, woordenlijst, about-velden, SKILL.md < 500 regels
```

Draai beide na elke wijziging. Na een nieuwe bron-commit: `check_citaten.py --schrijf-index` vernieuwt `data/paragrafen.json`.

## Data en gegenereerde tabellen

Er zijn geen bouwscripts nodig. MIM 1.2 verandert niet meer; de data in `data/` is één keer uit de tekst afgeleid en is nu zelf de bron. De controles houden data, markdown en MIM-tekst gelijk:

| Wat | Bron | Controle |
|---|---|---|
| citaten en §-verwijzingen in alle markdown | MIM-tekst (vastgepind) | `check_citaten.py` |
| `data/paragrafen.json` | MIM-tekst (vastgepind) | `check_citaten.py` (`--schrijf-index` zet hem opnieuw neer) |
| `data/metagegevens.json` | tabellen in MIM §3.2 en §4.3 | `check_data.py`, in beide richtingen |
| metagegevenstabellen in de bestanden in modelelementen/ | `data/metagegevens.json` | `check_kennisbank.py` (`--schrijf` zet ze opnieuw neer) |
| tabellen in `woordenlijst.md` | `data/woordenlijst.json` | `check_kennisbank.py` (`--schrijf`) |

Niet tegen de bron gecontroleerd: `data/elementen.json`, `data/waardebereik.json`, `data/woordenlijst.json` (synoniemen en Engelse termen zijn deels eigen werk).

Bekende vereenvoudiging in `metagegevens.json`: de achttien rijen "van toepassing op <element>" in de UML-tabel van Constraint (§3.2.6.1) staan als één regel "van toepassing op (constraint)".

## Bij een nieuwe MIM-versie

1. Zet `COMMIT` in `scripts/mim_bron.py` op de commit van de nieuwe vastgestelde versie, pas zo nodig `HOOFDSTUKKEN` en `BIJLAGEN` aan (volgorde uit `index.html`) en draai `check_citaten.py --schrijf-index`.
2. Lees de controle-uitvoer: citaten die niet meer kloppen wijzen naar gewijzigde tekst.
3. Draai `check_data.py` en pas `data/` aan waar de tabellen zijn veranderd; controleer `elementen.json` en `waardebereik.json` met de hand. Draai daarna `check_kennisbank.py --schrijf`.
4. Werk `versies.md` en `bekende-onduidelijkheden.md` bij.
5. Pas `mim-versie` in de frontmatter en de versie in `SKILL.md` aan.

## Schrijfregels

De schrijfwijzer van mim-kennis staat nog niet in deze repo. Kern: letterlijke tekst alleen in een blockquote die eindigt op `— MIM 1.2, §<nr> (normatief)` of `(niet-normatief, …)`; al het andere is eigen uitleg.

## Licenties

- MIM-tekst (alle citaten): CC BY 4.0, © Geonovum. Bron: <https://docs.geostandaarden.nl/mim/def-st-mim-20240613/>.
- `assets/mim.ttl` en `assets/mim-shapes.ttl`: uit Geonovum/MIM-Werkomgeving.
- Eigen tekst en scripts: EUPL-1.2 (voorstel, in lijn met de Geonovum-skillrepo's; nog te bevestigen).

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
└── beheer/                      schrijfwijzer, sjablonen, bouwscripts (niet in het skillpakket; nog niet in deze repo)

../tools/mim-kennis/             controles voor beheerders, niet in de skill
├── check_citaten.py             citaten en §-verwijzingen tegen de bron; schrijft data/paragrafen.json
└── check_kennisbank.py          frontmatter, links, gegenereerde tabellen, about-velden, lengte SKILL.md
```

## De MIM-tekst zit niet in de skill

De bron is de markdown in [Geonovum/MIM-Werkomgeving](https://github.com/Geonovum/MIM-Werkomgeving), vastgepind op commit `3130c277ec` ("Create DEF-mim-20240613.html", 13 juni 2024). Er is geen tag voor 1.2. Op deze commit zijn alle bronbestanden voor het laatst gewijzigd op of vóór 13 juni 2024, en alle 373 paragraafnummers, titels en ankers en alle 309 citaten kloppen met de gepubliceerde versie. Gebruik niet `master`: `MetamodelLD.md` is daar in juni 2025 nog gewijzigd.

`scripts/mim_bron.py` haalt een hoofdstuk op als dat nodig is, nummert de koppen zoals ReSpec dat doet (zelfde nummers, titels en ankers als de gepubliceerde versie, voor alle 373 paragrafen) en bewaart het in `~/.cache/mim-kennis/<commit>` (of `$MIM_BRON_CACHE`). Zonder netwerk en zonder cache geeft `mim.py paragraaf` exitcode 3 met de URL van de paragraaf.

Waarom: de citaten in de kennisbestanden zijn de waarde; de volledige tekst diende vooral om die te controleren. Dat gebeurt nu bij het bouwen, tegen de bron zelf.

## Controleren

Vanuit de root van de repo:

```bash
python3 tools/mim-kennis/check_citaten.py      # citaten woordelijk in de bron, §-verwijzingen, index (netwerk of cache nodig)
python3 tools/mim-kennis/check_kennisbank.py   # frontmatter, links, gegenereerde tabellen, about-velden, SKILL.md < 500 regels
```

Draai beide na elke wijziging. Na een nieuwe bron-commit: `check_citaten.py --schrijf-index` vernieuwt `data/paragrafen.json`.

## Herbouwen

Open punt: de bouwscripts in `beheer/` staan nog niet in deze repo. Tot die er zijn, kunnen `data/` (behalve `paragrafen.json`), `woordenlijst.md` en de gegenereerde blokken niet worden herbouwd. Ze moeten de markdown op de vastgepinde commit gaan lezen in plaats van de HTML. Oorspronkelijk:

```bash
python3 beheer/bouw/bouw_alles.py <pad>/MIM-Werkomgeving/DEF-mim-20240613.html
```

Nodig: Python 3.8+ en `beautifulsoup4` (alleen voor het omzetten van de HTML). Het script eindigt met de controle. Herbouwen op dezelfde bron geeft geen verschillen.

## Verpakken

```bash
python3 beheer/verpak.py <uitvoermap>
```

Maakt `mim-kennis.skill` (een zip van deze map zonder `beheer/` en zonder caches) en draait eerst de controle.

## Bij een nieuwe MIM-versie

1. Zet `COMMIT` in `scripts/mim_bron.py` op de commit van de nieuwe vastgestelde versie, pas zo nodig `HOOFDSTUKKEN` en `BIJLAGEN` aan (volgorde uit `index.html`) en draai `check_citaten.py --schrijf-index`.
2. Lees de controle-uitvoer: citaten die niet meer kloppen wijzen naar gewijzigde tekst.
3. Pas `beheer/bouw/maak_elementen.py` en `maak_waardebereik.py` aan als paragraafnummers of waarden zijn veranderd.
4. Werk `versies.md` en `bekende-onduidelijkheden.md` bij.
5. Pas `mim-versie` in de frontmatter en de versie in `SKILL.md` aan.

## Schrijfregels

Zie `beheer/schrijfwijzer.md`. Kern: letterlijke tekst alleen in een blockquote die eindigt op `— MIM 1.2, §<nr> (normatief)` of `(niet-normatief, …)`; al het andere is eigen uitleg.

## Licenties

- MIM-tekst (alle citaten): CC BY 4.0, © Geonovum. Bron: <https://docs.geostandaarden.nl/mim/def-st-mim-20240613/>.
- `assets/mim.ttl` en `assets/mim-shapes.ttl`: uit Geonovum/MIM-Werkomgeving.
- Eigen tekst en scripts: EUPL-1.2 (voorstel, in lijn met de Geonovum-skillrepo's; nog te bevestigen).

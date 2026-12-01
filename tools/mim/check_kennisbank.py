#!/usr/bin/env python3
"""check_kennisbank.py - controleert de skills mim-kennis en mim-combi zelf (alleen standaardbibliotheek).

Voor beheerders, niet in het skillpakket. Citaten en §-verwijzingen controleert
check_citaten.py (tegen de vastgepinde bron); dit script doet de rest.

Controles per skill:
  1. frontmatter: verplichte velden en toegestane waarden per kennisbestand
  2. links: relatieve links en bestandsnamen tussen backticks wijzen naar een bestaand bestand
  3. gegenereerde blokken (metagegevenstabellen) zijn gelijk aan data/metagegevens.json
  4. de tabellen in woordenlijst.md zijn gelijk aan data/woordenlijst.json
  5. SKILL.md telt minder dan 500 regels
  6. elk JSON-bestand in data/, sjablonen/, evaluatie/ en voorbeelden/bag/ heeft een veld 'about'
  7. modelcatalogi verwijzen naar bestaande veldkoppelingen en elementsamenvattingen
Over de skills heen:
  8. bestanden die in meer dan één skill staan, zijn gelijk (behalve SKILL.md en LEESMIJ.md)

De data in data/ is de bron voor de tabellen in de markdown. Pas je de data aan, draai dan
met --schrijf: dat zet de metagegevenstabellen en de woordenlijst opnieuw neer.

Gebruik: python3 tools/mim/check_kennisbank.py [<skill> ...] [--stil] [--schrijf]
Zonder skill: alle skills in tools/mim/skills.py.
Exitcode 0 = alles in orde, 1 = fouten gevonden.
"""
import filecmp
import json
import os
import re
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import skills  # noqa: E402

SLA_OVER = {"beheer", "assets", "evaluatie"}
STATUS = {"normatief", "toelichtend"}
VERPLICHT = ["id", "titel", "bron", "mim-versie", "status"]
ID_IS_BESTANDSNAAM = ("modelelementen/", "onderwerpen/", "onderscheidingen/", "uitdrukkingen/", "modellen-lezen/")
MAPPEN = "modelelementen|onderwerpen|onderscheidingen|uitdrukkingen|modellen-lezen|voorbeelden|sjablonen|evaluatie|data|scripts|assets"
ABOUT_MAPPEN = ("data", "sjablonen", "evaluatie", os.path.join("voorbeelden", "bag"))
BEGIN = re.compile(r"<!-- BEGIN GEGENEREERD: metagegevens ([a-z\-]+) -->")
EINDE = "<!-- EINDE GEGENEREERD -->"

# Per skill gezet in main(): de map van de skill en zijn scripts/mim.py.
BASIS = None
mim = None
fouten = []


def fout(bestand, tekst):
    fouten.append(f"{bestand}: {tekst}")


def kennisbestanden():
    for wortel, mappen, bestanden in os.walk(BASIS):
        rel = os.path.relpath(wortel, BASIS)
        if rel.split(os.sep)[0] in SLA_OVER:
            continue
        for b in bestanden:
            if b.endswith(".md"):
                yield os.path.relpath(os.path.join(wortel, b), BASIS)


def frontmatter(tekst):
    if not tekst.startswith("---\n"):
        return None, tekst
    eind = tekst.find("\n---", 4)
    if eind < 0:
        return None, tekst
    fm = {}
    for r in tekst[4:eind].split("\n"):
        m = re.match(r"^([a-z\-]+):\s*(.*)$", r)
        if m:
            fm[m.group(1)] = m.group(2).strip()
    return fm, tekst[eind + 4:]


def check_frontmatter(rel, fm):
    if rel in ("SKILL.md", "LEESMIJ.md") or rel.startswith("voorbeelden/"):
        return  # instructies, beheer en voorbeelden hebben geen kennisfrontmatter
    if fm is None:
        fout(rel, "frontmatter ontbreekt")
        return
    for v in VERPLICHT:
        if v not in fm:
            fout(rel, f"frontmatter mist '{v}'")
    if fm.get("status") and fm["status"] not in STATUS:
        fout(rel, f"status '{fm['status']}' niet in {sorted(STATUS)}")
    if fm.get("mim-versie") and fm["mim-versie"].strip('"') != "1.2":
        fout(rel, "mim-versie moet \"1.2\" zijn")
    if rel.startswith("modelelementen/") and "metaclass" not in fm:
        fout(rel, "frontmatter mist 'metaclass'")
    if fm.get("id") and rel.startswith(ID_IS_BESTANDSNAAM):
        verwacht = os.path.splitext(os.path.basename(rel))[0]
        if fm["id"] != verwacht:
            fout(rel, f"id '{fm['id']}' wijkt af van bestandsnaam '{verwacht}'")


def check_links(rel, tekst):
    map_ = os.path.dirname(os.path.join(BASIS, rel))
    for m in re.finditer(r"\]\(([^)#\s]+)(?:#[^)]*)?\)", tekst):
        doel = m.group(1)
        if re.match(r"^[a-z]+:", doel):
            continue
        if not os.path.exists(os.path.normpath(os.path.join(map_, doel))):
            fout(rel, f"link naar niet-bestaand bestand '{doel}'")
    for m in re.finditer(rf"`((?:{MAPPEN})/[^`\s]+?\.(?:md|json|csv|py|ttl))`", tekst):
        if "<" in m.group(1):
            continue  # sjabloon, bv. modelelementen/<naam>.md
        if not os.path.exists(os.path.join(BASIS, m.group(1))):
            fout(rel, f"verwijzing naar niet-bestaand bestand '{m.group(1)}'")
    for m in re.finditer(r"`([a-z\-]+\.md)`", tekst):
        b = m.group(1)
        if b in ("SKILL.md", "LEESMIJ.md") or os.path.exists(os.path.join(BASIS, b)):
            continue
        if os.path.exists(os.path.join(map_, b)):
            continue
        fout(rel, f"verwijzing naar niet-bestaand bestand '{b}'")


def vul_gegenereerd(tekst):
    """Geeft de tekst met alle metagegevensblokken opnieuw gegenereerd uit de data."""
    def blok(m):
        return f"{m.group(1)}\n{mim.markdown_tabel(m.group(2)).strip()}\n{EINDE}"
    return re.sub(r"(<!-- BEGIN GEGENEREERD: metagegevens ([a-z\-]+) -->).*?" + re.escape(EINDE),
                  blok, tekst, flags=re.S)


def check_gegenereerd(rel, tekst):
    for m in BEGIN.finditer(tekst):
        if tekst.find(EINDE, m.end()) < 0:
            fout(rel, f"gegenereerd blok '{m.group(1)}' zonder einde")
            return
    if vul_gegenereerd(tekst) != tekst:
        fout(rel, "metagegevenstabel wijkt af van data/metagegevens.json; draai met --schrijf")


WOORDENLIJST_KOPPEN = [("modelelement", "Modelelementen"), ("metagegeven", "Metagegevens"),
                       ("begrip", "Begrippen en onderwerpen"), ("oud", "Oude of vervallen termen"),
                       ("term-uml", "UML-termen"), ("term-ld", "Linked Data-termen"),
                       ("afkorting", "Afkortingen")]


def _sorteersleutel(s):
    s = unicodedata.normalize("NFKD", s)
    return "".join(c for c in s if not unicodedata.combining(c)).lower()


def vul_woordenlijst(md):
    """Geeft woordenlijst.md met alle termtabellen opnieuw gegenereerd uit de data."""
    termen = mim.laad("woordenlijst.json")["termen"]

    def rij(x):
        par = ", ".join("§" + p for p in x["paragrafen"]) or "-"
        bestand = f"`{x['bestand']}`" if x.get("bestand") else ""
        if x.get("let_op"):
            bestand += f" — {x['let_op']}"
        return f"| {x['term']} | {', '.join(x['synoniemen'])} | {', '.join(x['engels'])} | {par} | {bestand} |"

    for soort, kop in WOORDENLIJST_KOPPEN:
        rijen = sorted((rij(x) for x in termen if x["soort"] == soort),
                       key=lambda r: _sorteersleutel(r.split("|")[1]))
        voor, rest = md.split(f"## {kop}\n", 1)
        sectie, na = (rest.split("\n## ", 1) + [None])[:2]
        regels = sectie.split("\n")
        tabel = [i for i, r in enumerate(regels) if r.startswith("| ") and not r.startswith("| Term ")]
        regels[tabel[0]:tabel[-1] + 1] = rijen
        md = voor + f"## {kop}\n" + "\n".join(regels) + ("" if na is None else "\n## " + na)
    return md


def check_woordenlijst(schrijf):
    pad = os.path.join(BASIS, "woordenlijst.md")
    with open(pad, encoding="utf-8") as f:
        huidig = f.read()
    nieuw = vul_woordenlijst(huidig)
    if nieuw == huidig:
        return
    if schrijf:
        with open(pad, "w", encoding="utf-8") as f:
            f.write(nieuw)
    else:
        fout("woordenlijst.md", "wijkt af van data/woordenlijst.json; draai met --schrijf")


def check_about():
    for map_ in ABOUT_MAPPEN:
        pad = os.path.join(BASIS, map_)
        if not os.path.isdir(pad):
            continue
        for b in sorted(os.listdir(pad)):
            if b.endswith(".json"):
                with open(os.path.join(pad, b), encoding="utf-8") as f:
                    if "about" not in json.load(f):
                        fout(f"{map_}/{b}", "veld 'about' ontbreekt")


def check_modelcatalogi():
    """Elke modelcatalogus verwijst naar bestaande veldkoppelingen en samenvattingen."""
    for map_ in ("sjablonen", os.path.join("voorbeelden", "bag")):
        pad = os.path.join(BASIS, map_)
        if not os.path.isdir(pad):
            continue
        for b in os.listdir(pad):
            if not b.startswith("modelcatalogus"):
                continue
            with open(os.path.join(pad, b), encoding="utf-8") as f:
                cat = json.load(f)
            for p in cat.get("products", []):
                for k in ("verifiedMapping", "elementSummaries"):
                    if p.get(k) and not os.path.exists(os.path.join(pad, p[k])):
                        fout(f"{map_}/{b}", f"{p['id']}: {k} '{p[k]}' bestaat niet")


def controleer(skill, schrijf):
    global BASIS, mim
    BASIS = skills.pad(skill)
    mim = skills.laad(skill, "mim")
    n_bestanden = 0
    for rel in sorted(kennisbestanden()):
        with open(os.path.join(BASIS, rel), encoding="utf-8") as f:
            tekst = f.read()
        if schrijf and vul_gegenereerd(tekst) != tekst:
            tekst = vul_gegenereerd(tekst)
            with open(os.path.join(BASIS, rel), "w", encoding="utf-8") as f:
                f.write(tekst)
        fm, lijf = frontmatter(tekst)
        check_frontmatter(rel, fm)
        check_links(rel, lijf)
        check_gegenereerd(rel, lijf)
        n_bestanden += 1
    check_woordenlijst(schrijf)
    pad = os.path.join(BASIS, "SKILL.md")
    if os.path.exists(pad):
        n = sum(1 for _ in open(pad, encoding="utf-8"))
        if n >= 500:
            fout("SKILL.md", f"{n} regels; moet onder 500 blijven")
    else:
        fout("SKILL.md", "ontbreekt")
    check_about()
    check_modelcatalogi()
    return n_bestanden


def check_gedeeld(namen):
    """Bestanden die in meer dan één skill staan, moeten gelijk zijn."""
    gezien = {}
    for skill in namen:
        basis = skills.pad(skill)
        for wortel, _, bestanden in os.walk(basis):
            if "__pycache__" in wortel:
                continue
            for b in bestanden:
                rel = os.path.relpath(os.path.join(wortel, b), basis)
                if rel not in skills.EIGEN:
                    gezien.setdefault(rel, []).append(skill)
    n = 0
    for rel, waar in sorted(gezien.items()):
        if len(waar) < 2:
            continue
        n += 1
        eerste = skills.pad(waar[0], rel)
        for ander in waar[1:]:
            if not filecmp.cmp(eerste, skills.pad(ander, rel), shallow=False):
                fouten.append(f"{rel}: verschilt tussen {waar[0]} en {ander}; houd gedeelde bestanden gelijk")
    return n


def main():
    stil = "--stil" in sys.argv
    schrijf = "--schrijf" in sys.argv
    namen = skills.gekozen(sys.argv[1:])
    totaal = 0
    for skill in namen:
        n = controleer(skill, schrijf)
        if not stil or fouten:
            print(f"{skill}: {n} kennisbestanden gecontroleerd (citaten: zie check_citaten.py).")
        for f_ in fouten:
            print(f"  - {skill}/{f_}")
        if not fouten:
            print("  Geen fouten gevonden.")
        totaal += len(fouten)
        fouten.clear()
    if len(namen) > 1:
        n = check_gedeeld(namen)
        print(f"gedeeld: {n} bestanden staan in meer dan één skill.")
        for f_ in fouten:
            print("  - " + f_)
        if not fouten:
            print("  Allemaal gelijk.")
        totaal += len(fouten)
    return 1 if totaal else 0


if __name__ == "__main__":
    sys.exit(main())

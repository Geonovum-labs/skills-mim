#!/usr/bin/env python3
"""check_data.py - controleert data/metagegevens.json tegen de tabellen in de vastgepinde bron.

Voor beheerders, niet in het skillpakket. Alleen standaardbibliotheek.

metagegevens.json is één keer afgeleid uit de tabellen in MIM 1.2 §3.2 (UML) en §4.3 (LD).
MIM 1.2 verandert niet meer, dus de data hoeft niet herbouwd te worden; wel moet hij blijven
kloppen met de bron. Dit script controleert in beide richtingen:

  1. elke regel in metagegevens.json met een UML- of LD-deel staat als tabelrij in de
     genoemde paragraaf, met dezelfde kardinaliteit (en voor LD dezelfde eigenschap)
  2. elke tabelrij in §3.2 en §4.3 komt voor in metagegevens.json; rijen zonder
     kardinaliteit (groepskoppen, voorbeeldregels) tellen niet mee

Bekende uitzondering: §3.2.6.1 (Constraint) heeft achttien rijen "van toepassing op <element>";
metagegevens.json vat die samen tot één regel "van toepassing op (constraint)".

Gebruik: python3 tools/mim/check_data.py [<skill> ...]
Zonder skill: alle skills in tools/mim/skills.py.
Exitcode 0 = in orde, 1 = fouten.
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import skills  # noqa: E402

mim_bron = skills.laad(skills.SKILLS[0], "mim_bron")


def label(cel):
    """'**Naam√**' -> 'naam'; 'heeft **attribuut** /' -> 'heeft attribuut'."""
    s = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", cel)
    s = re.sub(r"[*`√/\\]", "", s)
    return re.sub(r"\s+", " ", s).strip().lower()


def kard(cel):
    return re.sub(r"\s+", "", cel.replace("\\*", "*").replace("`", ""))


def tabelrijen(tekst):
    """Geeft de rijen van alle tabellen als lijst van cellen (kopregels en scheidingsregels niet)."""
    rijen = []
    for r in tekst.split("\n"):
        r = r.strip()
        if not r.startswith("|"):
            continue
        cellen = [c.strip() for c in re.split(r"(?<!\\)\|", r.strip("|"))]
        if all(re.fullmatch(r":?-*:?", c) for c in cellen):
            continue
        if label(cellen[0]) == "aspect":
            continue
        rijen.append(cellen)
    return rijen


def main():
    par = mim_bron.alle_paragrafen(bestanden={"MetamodelUML.md", "MetamodelLD.md"})
    bron = {"uml": {}, "ld": {}}
    for nr, p in par.items():
        if nr.startswith("3.2."):
            bron["uml"][nr] = [(label(c[0]), kard(c[1]), None) for c in tabelrijen(p["tekst"]) if len(c) > 1]
        elif nr.startswith("4.3."):
            bron["ld"][nr] = [(label(c[0]), kard(c[2]), label(c[1])) for c in tabelrijen(p["tekst"]) if len(c) > 2]

    return max(controleer(skill, bron) for skill in skills.gekozen(sys.argv[1:]))


def controleer(skill, bron):
    with open(skills.pad(skill, "data", "metagegevens.json"), encoding="utf-8") as f:
        regels = json.load(f)["regels"]

    fouten, gebruikt = [], set()
    for r in regels:
        for kant in ("uml", "ld"):
            d = r[kant]
            if not d:
                continue
            nr = d["paragraaf"]
            wat = f"{r['element']}{' [' + r['variant'] + ']' if r['variant'] else ''} / {r['metagegeven']} ({kant.upper()} §{nr})"
            rijen = bron[kant].get(nr)
            if rijen is None:
                fouten.append(f"{wat}: §{nr} heeft geen tabel in de bron")
                continue
            l = label(d["label_in_bron"])
            kandidaten = [(i, x) for i, x in enumerate(rijen) if x[0] == l]
            if not kandidaten:
                fouten.append(f"{wat}: rij '{d['label_in_bron']}' niet gevonden")
                continue
            goed = [(i, x) for i, x in kandidaten if x[1] == kard(d["kardinaliteit"])
                    and (kant == "uml" or x[2] == label(d.get("ld_eigenschap") or ""))]
            if not goed:
                fouten.append(f"{wat}: data {d['kardinaliteit']} {d.get('ld_eigenschap') or ''}, "
                              f"bron {', '.join(x[1] + ' ' + (x[2] or '') for _, x in kandidaten)}")
                continue
            gebruikt |= {(kant, nr, i) for i, _ in goed}

    def uitzondering(kant, nr, x):
        return not x[1] or (kant, nr) == ("uml", "3.2.6.1") and x[0].startswith("van toepassing op ")

    ontbreekt = [f"{kant.upper()} §{nr}: rij '{x[0]}' ({x[1]}) staat niet in metagegevens.json"
                 for kant in bron for nr, rijen in bron[kant].items()
                 for i, x in enumerate(rijen)
                 if (kant, nr, i) not in gebruikt and not uitzondering(kant, nr, x)]

    n_bron = sum(len(v) for k in bron for v in bron[k].values())
    print(f"{skill}: {len(regels)} regels in metagegevens.json, {n_bron} tabelrijen in §3.2 en §4.3 "
          f"({mim_bron.REPO}@{mim_bron.COMMIT[:10]}).")
    alle = fouten + ontbreekt
    if alle:
        print(f"  {len(alle)} fout(en):")
        for f_ in alle:
            print("  - " + f_)
        return 1
    print("  Geen fouten gevonden.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""check_citaten.py - controleert de citaten in mim-kennis en mim-combi tegen de vastgepinde MIM 1.2-bron.

Voor beheerders, niet in het skillpakket. Alleen standaardbibliotheek.

Controles:
  1. elk citaat (blockquote die eindigt op '— MIM 1.2, §<nr> (...)') staat woordelijk
     in die paragraaf (inclusief subparagrafen) van de bron
  2. elke '§<nr>' in de tekst en in frontmatter 'bron' bestaat in MIM 1.2
  3. data/paragrafen.json is gelijk aan wat de bron oplevert

De bron is de markdown in Geonovum/MIM-Werkomgeving op de commit in
scripts/mim_bron.py. Het eerste gebruik haalt die op (netwerk nodig) en bewaart hem
in de cache; zie mim_bron.cachemap().

Gebruik: python3 tools/mim/check_citaten.py [<skill> ...] [--schrijf-index]
Zonder skill: alle skills in tools/mim/skills.py.
Exitcode 0 = in orde, 1 = fouten.
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import skills  # noqa: E402

mim_bron = skills.laad(skills.SKILLS[0], "mim_bron")  # gedeeld; check_kennisbank bewaakt dat ze gelijk zijn

SLA_OVER = {"beheer", "assets", "evaluatie"}
CITAAT_BRON = re.compile(r"^—\s*MIM 1\.2,\s*§([0-9][0-9.]*[0-9]|[0-9])\s*(?:\(([^)]*)\))?\s*$")

fouten = []


def fout(bestand, tekst):
    fouten.append(f"{bestand}: {tekst}")


XREF = {}  # anker -> zoals ReSpec een [[[#anker]]]-verwijzing toont, bv. "1.11 Alternatieven"


def norm(s):
    """Vergelijkbare platte tekst uit de bron of een citaat (beide via mim_bron.leesbaar)."""
    s = mim_bron.leesbaar(s, XREF)
    s = s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"').replace("´", "'")
    s = s.replace("\\|", "|")
    s = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", s)          # markdown-link/-afbeelding -> tekst
    s = re.sub(r"[`*_]", "", s)
    s = re.sub(r"^\s*>\s?", "", s, flags=re.M)
    s = re.sub(r"^\s*(?:[-*+]|\d+\.)\s+", "", s, flags=re.M)
    return re.sub(r"\s+", " ", s).strip()


def index_json(index):
    """Eén paragraaf per regel: klein, en toch met grep of het oog te doorzoeken."""
    kop = {k: v for k, v in index.items() if k != "paragrafen"}
    regels = [json.dumps(p, ensure_ascii=False) for p in index["paragrafen"]]
    return (json.dumps(kop, ensure_ascii=False, indent=1)[:-2]
            + ',\n "paragrafen": [\n  ' + ",\n  ".join(regels) + "\n ]\n}\n")


def zonder_codeblokken(tekst):
    uit, binnen = [], False
    for r in tekst.split("\n"):
        if r.strip().startswith("```"):
            binnen = not binnen
            uit.append("")
            continue
        uit.append("" if binnen else r)
    return "\n".join(uit)


def frontmatter(tekst):
    if not tekst.startswith("---\n"):
        return {}, tekst
    eind = tekst.find("\n---", 4)
    fm = {}
    for r in tekst[4:eind].split("\n"):
        m = re.match(r"^([a-z\-]+):\s*(.*)$", r)
        if m:
            fm[m.group(1)] = m.group(2).strip()
    return fm, tekst[eind + 4:]


def kennisbestanden(skill):
    basis = skills.pad(skill)
    for wortel, _, bestanden in os.walk(basis):
        rel = os.path.relpath(wortel, basis)
        if rel.split(os.sep)[0] in SLA_OVER:
            continue
        for b in bestanden:
            if b.endswith(".md"):
                yield os.path.relpath(os.path.join(wortel, b), basis)


def main():
    paragrafen = mim_bron.alle_paragrafen()
    for nr, p in paragrafen.items():
        XREF[p["anker"]] = mim_bron.xref_tekst(nr, p["titel"])
    genorm = {}

    def bron(nr):
        if nr not in genorm:
            genorm[nr] = norm("\n".join(s["tekst"] for k, s in paragrafen.items()
                                        if k == nr or k.startswith(nr + ".")))
        return genorm[nr]

    index = {
        "about": "Index van alle genummerde paragrafen van MIM 1.2 (vastgestelde versie 13 juni 2024). "
                 "De tekst zelf zit niet in de skill: scripts/mim.py paragraaf <nr> haalt hem op uit de "
                 "vastgepinde bron, of open <publicatie>#<anker>. Gegenereerd door tools/mim/check_citaten.py.",
        "publicatie": mim_bron.PUBLICATIE,
        "bron": f"https://github.com/{mim_bron.REPO}/tree/{mim_bron.COMMIT}",
        "licentie": "CC BY 4.0",
        "paragrafen": mim_bron.index(),
    }
    totaal = 0
    for skill in skills.gekozen(sys.argv[1:]):
        controleer(skill, paragrafen, bron, index)
        totaal += len(fouten)
        fouten.clear()
    return 1 if totaal else 0


def controleer(skill, paragrafen, bron, index):
    n_citaten = n_bestanden = 0
    for rel_ in sorted(kennisbestanden(skill)):
        rel = f"{skill}/{rel_}"
        with open(skills.pad(skill, rel_), encoding="utf-8") as f:
            fm, lijf = frontmatter(f.read())
        n_bestanden += 1
        lijf = zonder_codeblokken(lijf)
        blok = []
        for r in lijf.split("\n") + [""]:
            if r.startswith(">"):
                blok.append(re.sub(r"^>\s?", "", r))
                continue
            while blok and not blok[-1].strip():
                blok.pop()
            if blok:
                m = CITAAT_BRON.match(blok[-1].strip())
                if m:
                    n_citaten += 1
                    nr, aard = m.group(1), m.group(2) or ""
                    if nr not in paragrafen:
                        fout(rel, f"citaat verwijst naar onbekende §{nr}")
                    else:
                        if not aard.startswith(("normatief", "niet-normatief")):
                            fout(rel, f"citaat §{nr}: aard moet beginnen met 'normatief' of 'niet-normatief'")
                        for deel in re.split(r"\[…\]|\[\.\.\.\]", "\n".join(blok[:-1])):
                            d = norm(deel)
                            if d and d not in bron(nr):
                                fout(rel, f"citaat §{nr} staat niet letterlijk in de bron: '{d[:90]}…'")
            blok = []
        for m in re.finditer(r"§\s?([0-9]+(?:\.[0-9]+)*)", lijf):
            if m.group(1) not in paragrafen:
                fout(rel, f"verwijzing naar onbekende §{m.group(1)}")
        for nr in re.findall(r"[0-9]+(?:\.[0-9]+)*", fm.get("bron", "")):
            if nr not in paragrafen:
                fout(rel, f"frontmatter bron noemt onbekende §{nr}")

    pad = skills.pad(skill, "data", "paragrafen.json")
    if "--schrijf-index" in sys.argv:
        with open(pad, "w", encoding="utf-8") as f:
            f.write(index_json(index))
    elif not os.path.exists(pad):
        fout(f"{skill}/data/paragrafen.json", "ontbreekt; draai met --schrijf-index")
    else:
        with open(pad, encoding="utf-8") as f:
            if json.load(f) != index:
                fout(f"{skill}/data/paragrafen.json", "wijkt af van de bron; draai met --schrijf-index")

    print(f"{skill}: {n_bestanden} kennisbestanden, {n_citaten} citaten gecontroleerd tegen "
          f"{mim_bron.REPO}@{mim_bron.COMMIT[:10]}.")
    if fouten:
        print(f"  {len(fouten)} fout(en):")
        for f_ in fouten:
            print("  - " + f_)
    else:
        print("  Geen fouten gevonden.")


if __name__ == "__main__":
    sys.exit(main())

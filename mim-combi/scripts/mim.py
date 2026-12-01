#!/usr/bin/env python3
"""mim.py - deterministisch opzoeken in de kennisbank mim-kennis (MIM 1.2).

Alleen Python-standaardbibliotheek. Elke uitvoer noemt de MIM-paragraaf.
Vindt het script iets niet, dan zegt het dat (exitcode 1). Verzin dan niets.

Opdrachten:
  paragraaf <nr> [--met-sub]          letterlijke MIM-tekst van een paragraaf, bv. 2.3.2.1
                                      (haalt de tekst op uit de vastgepinde bron; zie mim_bron.py)
  zoek <term>                         term, synoniem of Engelse term -> bestand en paragraaf
  element <naam>                      gegevens van een modelelement (stereotype, LD-klasse, paragrafen)
  metagegeven <element> [<naam>]      metagegevens van een element: kardinaliteit UML en LD, verplicht
        [--variant <tekst>]           alleen deze variant, bv. "alt 1" of "objecttypen"
  waarden <metagegeven>               toegestane waarden en defaultwaarde
  lijst elementen|metagegevens|termen alle namen die het script kent

Optie --json geeft machineleesbare uitvoer.
Exitcodes: 0 gevonden, 1 NIET GEVONDEN (bestaat niet), 2 gebruik, 3 NIET BESCHIKBAAR (paragraaf
bestaat, maar de tekst kon niet worden opgehaald: geen netwerk en niet in de cache), 4 NIET IN DE
TABEL (metagegeven bestaat in MIM 1.2, maar staat niet in de tabel van dit element).

Exacte namen gaan voor. Is er geen exacte match, dan zoekt het script op een deel van de naam en
begint de uitvoer met "LET OP: geen exacte match". Met --json heeft elke treffer "match": "exact" of
"deel". Controleer bij "deel" of het gevonden item echt bedoeld is.

Zonder Python: zie de tabel 'Zonder scripts' in SKILL.md; dezelfde gegevens staan in data/*.json.
"""
import json
import os
import re
import sys
import difflib
import unicodedata

BASIS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(BASIS, "data")
sys.path.insert(0, os.path.join(BASIS, "scripts"))


def laad(naam):
    with open(os.path.join(DATA, naam), encoding="utf-8") as f:
        return json.load(f)


def sleutel(s):
    """Vergelijkingssleutel: kleine letters, zonder accenten, «», streepjes en spaties."""
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = s.lower().replace("«", "").replace("»", "")
    s = re.sub(r"^mim:", "", s)
    return re.sub(r"[\s_\-./]+", "", s)


def exact_of_deel(items, k, namen_van):
    """Geeft (treffers, exact). Exacte sleutel-match gaat voor; anders een deel van de naam."""
    exact = [x for x in items if any(sleutel(n) == k for n in namen_van(x))]
    if exact:
        return exact, True
    if len(k) < 3:
        return [], False
    return [x for x in items if any(k in sleutel(n) for n in namen_van(x))], False


def waarschuw_deel(gezocht, gevonden, als_json):
    """Meldt een niet-exacte match; in tekstmodus vóór de uitvoer."""
    if not als_json:
        print(f"LET OP: geen exacte match voor '{gezocht}'. Gevonden op een deel van de naam: "
              f"{', '.join(gevonden)}. Controleer of dit bedoeld is.\n")


def met_match(items, exact):
    return [dict(x, match="exact" if exact else "deel") for x in items]


# ---------------------------------------------------------------- paragrafen
# De MIM-tekst zit niet in de skill. data/paragrafen.json zegt welke paragrafen er zijn;
# de tekst komt op afroep uit de vastgepinde bron (scripts/mim_bron.py).
def laad_index():
    return {p["nr"]: p for p in laad("paragrafen.json")["paragrafen"]}


def paragraaf_tekst(nr, met_sub=False):
    """Geeft de paragraaf, of None als hij niet bestaat. Gooit mim_bron.NietBeschikbaar."""
    import mim_bron
    nr = nr.strip().lstrip("§").rstrip(".")
    index = laad_index()
    if nr not in index:
        return None
    nodig = {mim_bron.bestand_van(k) for k in index if k == nr or k.startswith(nr + ".")} - {None}
    par = mim_bron.alle_paragrafen(bestanden=nodig)
    p = par[nr]
    xref = {i["anker"]: mim_bron.xref_tekst(k, i["titel"]) for k, i in index.items()}
    if met_sub:
        tekst = "\n\n".join(f"§{k} {s['titel']}\n\n{mim_bron.leesbaar(s['tekst'], xref)}"
                            for k, s in par.items() if k == nr or k.startswith(nr + "."))
    else:
        tekst = mim_bron.leesbaar(p["tekst"], xref)
    return {"nr": nr, "titel": p["titel"], "bestand": p["bestand"], "tekst": tekst,
            "url": mim_bron.url(index[nr]["anker"])}


def cmd_paragraaf(args, als_json):
    import mim_bron
    if not args:
        return gebruik()
    met_sub = "--met-sub" in args
    nr = [a for a in args if not a.startswith("--")][0].strip().lstrip("§").rstrip(".")
    try:
        p = paragraaf_tekst(nr, met_sub)
    except mim_bron.NietBeschikbaar as e:
        i = laad_index()[nr]
        melding = (f"§{nr} {i['titel']} bestaat, maar de tekst zit niet in de skill en kon niet "
                   f"worden opgehaald ({e}). Lees hem op {mim_bron.url(i['anker'])}")
        if als_json:
            print(json.dumps({"beschikbaar": False, "nr": nr, "titel": i["titel"],
                              "url": mim_bron.url(i["anker"]), "melding": melding}, ensure_ascii=False))
        else:
            print("NIET BESCHIKBAAR: " + melding)
        return 3
    if p is None:
        return niet_gevonden(f"Paragraaf §{nr} bestaat niet in MIM 1.2 (zie data/paragrafen.json).", als_json)
    p["bron"] = "MIM 1.2, vastgestelde versie 13 juni 2024 (CC BY 4.0)"
    if als_json:
        print(json.dumps(p, ensure_ascii=False, indent=1))
    else:
        print(f"MIM 1.2 §{p['nr']} {p['titel']}  [{p['url']}]\n")
        print(p["tekst"] or "(geen eigen tekst; zie subparagrafen met --met-sub)")
    return 0


# ---------------------------------------------------------------- woordenlijst
def cmd_zoek(args, als_json):
    if not args:
        return gebruik()
    term = " ".join(a for a in args if not a.startswith("--"))
    w = laad("woordenlijst.json")["termen"]
    k = sleutel(term)
    treffers, exact = exact_of_deel(
        w, k, lambda t: [t["term"]] + t.get("synoniemen", []) + t.get("engels", []))
    meer = len(treffers) > 8
    treffers = treffers[:8]
    if not treffers:
        alle = {}
        for t in w:
            for n in [t["term"]] + t.get("synoniemen", []) + t.get("engels", []):
                alle[sleutel(n)] = t["term"]
        bijna = difflib.get_close_matches(k, list(alle), n=5, cutoff=0.75)
        tekst = f"'{term}' staat niet in de woordenlijst van mim-kennis."
        if bijna:
            tekst += " Bedoelde u: " + ", ".join(sorted({alle[b] for b in bijna})) + "?"
        tekst += " Meld de gebruiker dat de kennisbank dit niet bevat (zie SKILL.md, grondregel 4)."
        return niet_gevonden(tekst, als_json)
    if als_json:
        print(json.dumps(met_match(treffers, exact), ensure_ascii=False, indent=1))
    else:
        if not exact:
            waarschuw_deel(term, [t["term"] for t in treffers] + (["…"] if meer else []), als_json)
        for t in treffers:
            print(f"{t['term']}  ({t['soort']})")
            if t.get("paragrafen"):
                print("  MIM 1.2:   " + ", ".join("§" + p for p in t["paragrafen"]))
            print("  bestand:   " + t["bestand"])
            if t.get("synoniemen"):
                print("  ook:       " + ", ".join(t["synoniemen"]))
            if t.get("engels"):
                print("  Engels:    " + ", ".join(t["engels"]))
            if t.get("let_op"):
                print("  let op:    " + t["let_op"])
            print()
    return 0


# ---------------------------------------------------------------- elementen
def zoek_element(naam):
    els = laad("elementen.json")["elementen"]
    k = sleutel(naam)
    for e in els:
        namen = [e["id"], e["naam"]] + e.get("synoniemen", [])
        if e["ld"].get("klasse"):
            namen += re.findall(r"mim:([A-Za-z]+)", e["ld"]["klasse"])
        if any(sleutel(n) == k for n in namen):
            return e
    return None


def cmd_element(args, als_json):
    if not args:
        return gebruik()
    naam = " ".join(a for a in args if not a.startswith("--"))
    e = zoek_element(naam)
    if e is None:
        namen = [x["naam"] for x in laad("elementen.json")["elementen"]]
        bijna = difflib.get_close_matches(naam, namen, n=3, cutoff=0.6)
        return niet_gevonden(f"'{naam}' is geen MIM 1.2-modelelement in deze kennisbank."
                             + (f" Bedoelde u: {', '.join(bijna)}?" if bijna else "")
                             + " Gebruik 'zoek' voor andere termen.", als_json)
    if als_json:
        print(json.dumps(e, ensure_ascii=False, indent=1))
        return 0
    p = e["paragrafen"]
    print(f"{e['naam']}  (groep: {e['groep']})")
    print(f"  bestand:          {e['bestand']}")
    print(f"  definitie:        MIM 1.2 §{p['algemeen']}")
    if p["uml"]:
        print(f"  UML:              " + ", ".join("§" + x for x in p["uml"]))
    if p["ld"]:
        print(f"  Linked Data:      " + ", ".join("§" + x for x in p["ld"]))
    if p["transformatie"]:
        print(f"  transformatie:    " + ", ".join("§" + x for x in p["transformatie"]))
    if p["afspraken_regels"]:
        print(f"  afspraken/regels: " + ", ".join("§" + x for x in p["afspraken_regels"]))
    print(f"  UML-stereotype:   {e['uml'].get('stereotype') or '-'}")
    print(f"  UML-metaclass:    {e['uml'].get('uml_metaclass') or '-'}   (EA: {e['uml'].get('ea') or '-'})")
    print(f"  LD-klasse:        {e['ld'].get('klasse') or '-'}")
    if e.get("opmerking"):
        print(f"  opmerking:        {e['opmerking']}")
    return 0


# ---------------------------------------------------------------- metagegevens
def _metagegeven_namen(r):
    """Namen waaronder een regel te vinden is: naam, naam zonder 'heeft', labels in de tabellen."""
    namen = [r["metagegeven"], re.sub(r"^heeft\s+", "", r["metagegeven"])]
    return namen + [x["label_in_bron"] for x in (r["uml"], r["ld"]) if x and x.get("label_in_bron")]


def metagegevens_van(element_id, naam=None, variant=None):
    """Geeft (regels, exact). Zonder naam is exact altijd True."""
    regels = laad("metagegevens.json")["regels"]
    res = [r for r in regels if r["element"] == element_id]
    if variant:
        v = sleutel(variant)
        res = [r for r in res if r["variant"] and v in sleutel(r["variant"])]
    if not naam:
        return res, True
    return exact_of_deel(res, sleutel(naam), _metagegeven_namen)


def markdown_tabel(element_id):
    """Tabel zoals opgenomen in modelelementen/<id>.md (gegenereerd blok)."""
    regels, _ = metagegevens_van(element_id)
    if not regels:
        return "_MIM 1.2 geeft voor dit element geen eigen metagegevenstabel in §3.2 of §4.3._\n"
    varianten = []
    for r in regels:
        if r["variant"] not in varianten:
            varianten.append(r["variant"])
    uit = []
    for v in varianten:
        if v:
            uit.append(f"**Variant: {v}**\n")
        uit.append("| Metagegeven | Betekenis | UML | LD | Verplicht | Verschil UML/LD |")
        uit.append("|---|---|---|---|---|---|")
        for r in [x for x in regels if x["variant"] == v]:
            u = r["uml"]
            l = r["ld"]
            uc = f"`{u['kardinaliteit']}` (§{u['paragraaf']})" if u else "-"
            lc = f"`{l['kardinaliteit']}` (§{l['paragraaf']})" if l else "-"
            pa = " / ".join("§" + x.strip() for x in r["paragraaf_algemeen"].split("/")) if r["paragraaf_algemeen"] else "-"
            vs = "ja" if r["verschil"] else ""
            uit.append(f"| {r['metagegeven']} | {pa} | {uc} | {lc} | {r['verplicht']} | {vs} |")
        uit.append("")
    return "\n".join(uit)


def cmd_metagegeven(args, als_json):
    pos = [a for a in args if not a.startswith("--")]
    variant = None
    if "--variant" in args:
        i = args.index("--variant")
        if i + 1 < len(args):
            variant = args[i + 1]
            pos = [a for a in pos if a != variant]
    if not pos:
        return gebruik()
    e = zoek_element(pos[0])
    if e is None:
        return niet_gevonden(f"'{pos[0]}' is geen MIM 1.2-modelelement in deze kennisbank.", als_json)
    naam = " ".join(pos[1:]) if len(pos) > 1 else None
    res, exact = metagegevens_van(e["id"], naam, variant)
    if not res:
        if naam:
            return niet_in_tabel(e, naam, variant, als_json)
        return niet_gevonden(f"MIM 1.2 geeft voor {e['naam']} geen metagegevenstabel.", als_json)
    if als_json:
        print(json.dumps(met_match(res, exact), ensure_ascii=False, indent=1))
        return 0
    if not exact:
        waarschuw_deel(naam, sorted({r["metagegeven"] for r in res}), als_json)
    print(f"Metagegevens van {e['naam']} volgens MIM 1.2 (§3.2 UML, §4.3 LD):\n")
    for r in res:
        v = f" [{r['variant']}]" if r["variant"] else ""
        u = r["uml"]
        l = r["ld"]
        print(f"- {r['metagegeven']}{v}: {r['verplicht']}")
        if r["paragraaf_algemeen"]:
            print(f"    betekenis: §{r['paragraaf_algemeen']}")
        print(f"    UML: {u['kardinaliteit'] + ' (§' + u['paragraaf'] + ')' if u else 'niet in de UML-tabel'}")
        ldt = 'niet in de LD-tabel'
        if l:
            ldt = l['kardinaliteit'] + ' (§' + l['paragraaf'] + ')'
            if l.get('ld_eigenschap'):
                ldt += ', eigenschap ' + l['ld_eigenschap']
        print(f"    LD:  {ldt}")
        if r["verschil"]:
            print(f"    let op: {r['verschil']} - niet zelf oplossen, meld het verschil.")
    return 0


def niet_in_tabel(e, naam, variant, als_json):
    """Metagegeven niet gevonden bij dit element: bestaat het elders in MIM 1.2?"""
    k = sleutel(naam)
    elders = [r for r in laad("metagegevens.json")["regels"]
              if any(sleutel(n) == k for n in _metagegeven_namen(r))]
    tabellen = "§" + ", §".join(e["paragrafen"]["uml"] + e["paragrafen"]["ld"])
    if not elders:
        bekend = sorted({r["metagegeven"] for r in laad("metagegevens.json")["regels"]})
        bijna = difflib.get_close_matches(naam, bekend, n=3, cutoff=0.6)
        return niet_gevonden(f"'{naam}' is geen metagegeven in de tabellen van MIM 1.2."
                             + (f" Bedoelde u: {', '.join(bijna)}?" if bijna else "")
                             + " Gebruik 'lijst metagegevens' of 'zoek'.", als_json)
    mg = elders[0]["metagegeven"]
    bij = sorted({zoek_element(r["element"])["naam"] for r in elders if zoek_element(r["element"])})
    v = f" (variant {variant})" if variant else ""
    melding = (f"Het metagegeven {mg} staat niet in de tabel van {e['naam']}{v} ({tabellen}); "
               f"wel bij: {', '.join(bij)}. MIM 1.2 noemt per element alleen de metagegevens die het "
               "heeft; een verbod staat er niet letterlijk. Zeg dat het niet in de tabel staat, "
               "niet dat het verboden is. Een extensie kan het toevoegen.")
    if als_json:
        print(json.dumps({"gevonden": False, "in_tabel": False, "metagegeven": mg, "element": e["naam"],
                          "wel_bij": bij, "tabellen": tabellen, "melding": melding}, ensure_ascii=False))
    else:
        print("NIET IN DE TABEL: " + melding)
    return 4


def cmd_waarden(args, als_json):
    if not args:
        return gebruik()
    naam = " ".join(a for a in args if not a.startswith("--"))
    k = sleutel(naam)
    w = laad("waardebereik.json")["metagegevens"]
    res, exact = exact_of_deel(w, k, lambda x: [x["metagegeven"]])
    if not res:
        return niet_gevonden(f"Voor '{naam}' legt MIM 1.2 geen waardebereik of default vast in §2.4.5 "
                             "(of het metagegeven bestaat niet). Zie metagegevens.md.", als_json)
    if als_json:
        print(json.dumps(met_match(res, exact), ensure_ascii=False, indent=1))
        return 0
    if not exact:
        waarschuw_deel(naam, [x["metagegeven"] for x in res], als_json)
    for x in res:
        print(x["metagegeven"])
        if x.get("waarden"):
            print(f"  waarden: {', '.join(x['waarden'])}  (§{x['paragraaf_waarden']})")
        elif x.get("patroon"):
            print(f"  patroon: {x['patroon']}  (§{x['paragraaf_waarden']})")
        else:
            print("  waarden: geen waardebereik vastgelegd in §2.4.5.1")
        if x.get("ld_waarden"):
            print(f"  LD:      {', '.join(x['ld_waarden'])}  (§{x['paragraaf_ld']})")
        print(f"  default: {x['default'] + '  (§' + x['paragraaf_default'] + ')' if x.get('default') else 'geen default'}")
        if x.get("opmerking"):
            print(f"  let op:  {x['opmerking']}")
    return 0


def cmd_lijst(args, als_json):
    soort = args[0] if args else "elementen"
    if soort.startswith("element"):
        namen = [e["naam"] for e in laad("elementen.json")["elementen"]]
    elif soort.startswith("metagegeven"):
        namen = sorted({r["metagegeven"] for r in laad("metagegevens.json")["regels"]})
    elif soort.startswith("term"):
        namen = sorted(t["term"] for t in laad("woordenlijst.json")["termen"])
    else:
        return gebruik()
    print(json.dumps(namen, ensure_ascii=False) if als_json else "\n".join(namen))
    return 0


# ---------------------------------------------------------------- algemeen
def niet_gevonden(tekst, als_json):
    if als_json:
        print(json.dumps({"gevonden": False, "melding": tekst}, ensure_ascii=False))
    else:
        print("NIET GEVONDEN: " + tekst)
    return 1


def gebruik():
    print(__doc__)
    return 2


def main(argv):
    als_json = "--json" in argv
    argv = [a for a in argv if a != "--json"]
    if not argv:
        return gebruik()
    cmd, args = argv[0], argv[1:]
    tabel = {"paragraaf": cmd_paragraaf, "zoek": cmd_zoek, "element": cmd_element,
             "metagegeven": cmd_metagegeven, "metagegevens": cmd_metagegeven,
             "waarden": cmd_waarden, "lijst": cmd_lijst}
    if cmd not in tabel:
        return gebruik()
    return tabel[cmd](args, als_json)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

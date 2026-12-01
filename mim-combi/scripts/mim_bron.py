#!/usr/bin/env python3
"""mim_bron.py - de letterlijke MIM 1.2-tekst uit de bron, op afroep (alleen standaardbibliotheek).

De kennisbank bevat de volledige MIM-tekst niet. De bron is de markdown in
Geonovum/MIM-Werkomgeving, vastgepind op de commit van de vastgestelde versie van
13 juni 2024. Dit script haalt een hoofdstuk op, nummert de koppen zoals ReSpec dat
doet in de gepubliceerde versie, en geeft de tekst per paragraaf.

Ophalen gebeurt alleen als het nodig is. Opgehaalde hoofdstukken worden bewaard in
een cachemap (standaard ~/.cache/mim-kennis/<commit>, of $MIM_BRON_CACHE).
Zonder netwerk en zonder cache is de tekst niet beschikbaar; zie mim.py paragraaf.
"""
import html
import os
import re
import unicodedata
import urllib.request

REPO = "Geonovum/MIM-Werkomgeving"
COMMIT = "3130c277ec638b26e845aac3cf6227ad8b620d33"  # Create DEF-mim-20240613.html, 13 juni 2024
PUBLICATIE = "https://docs.geostandaarden.nl/mim/def-st-mim-20240613/"
RAW = f"https://raw.githubusercontent.com/{REPO}/{COMMIT}/"

# Volgorde en nummering zoals in index.html van dezelfde commit.
# (bestand, hoofdstuknummer of None, niveau van de hoofdstukkop in het bestand)
HOOFDSTUKKEN = [
    ("Inleiding.md", "1", 1),
    ("MetamodelAlgemeen.md", "2", 1),
    ("MetamodelUML.md", "3", 1),
    ("MetamodelLD.md", "4", 1),
    ("AfsprakenRegels.md", "5", 1),
]
BIJLAGEN_NR = "6"
CONFORMITEIT_NR = "7"
# Standaardtekst die ReSpec invoegt; staat niet in de markdown (overgenomen uit DEF-mim-20240613.html).
CONFORMITEIT_TEKST = ("Naast onderdelen die als niet normatief gemarkeerd zijn, zijn ook alle diagrammen, "
                      "voorbeelden, en noten in dit document niet normatief. Verder is alles in dit "
                      "document normatief.")
BIJLAGEN = [  # de eerste kop van elk bestand wordt 6.1, 6.2, ...
    "Diagrammen.md",
    "TemplateNaamgevingsconventies.md",
    "VertalingEngels.md",
    "TransformatieRDF.md",
    "Versielog.md",
]


class NietBeschikbaar(Exception):
    """De brontekst kon niet worden opgehaald en staat niet in de cache."""


def cachemap():
    return os.environ.get("MIM_BRON_CACHE") or os.path.join(
        os.path.expanduser("~"), ".cache", "mim-kennis", COMMIT[:12])


def haal(bestand, netwerk=True):
    """Geeft de markdown van één bronbestand; uit de cache, anders van GitHub."""
    pad = os.path.join(cachemap(), bestand)
    if os.path.exists(pad):
        with open(pad, encoding="utf-8") as f:
            return f.read()
    if not netwerk:
        raise NietBeschikbaar(bestand)
    try:
        with urllib.request.urlopen(RAW + bestand, timeout=30) as r:
            tekst = r.read().decode("utf-8")
    except OSError as e:
        raise NietBeschikbaar(f"{bestand}: {e}") from e
    try:  # cache is een gemak; een map zonder schrijfrechten mag het ophalen niet breken
        os.makedirs(os.path.dirname(pad), exist_ok=True)
        with open(pad, "w", encoding="utf-8") as f:
            f.write(tekst)
    except OSError:
        pass
    return tekst


def anker(titel):
    """Anker zoals ReSpec het maakt: kleine letters zonder accenten, al het andere -> '-'."""
    s = unicodedata.normalize("NFKD", titel)
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def schoon_titel(titel):
    """Kop zonder markdown-opmaak, zoals hij in de gepubliceerde versie staat."""
    return re.sub(r"\s+", " ", re.sub(r"[*_`]", "", titel)).strip()


KOP = re.compile(r"^ {0,3}(#{1,6})\s+(.*?)\s*#*\s*$")


def xref_tekst(nr, titel):
    """Zoals ReSpec een [[[#anker]]]-verwijzing toont: '4. Titel' of '1.11 Titel'."""
    return f"{nr}. {titel}" if "." not in nr else f"{nr} {titel}"


def leesbaar(tekst, xref):
    """Brontekst zoals hij in de gepubliceerde versie te lezen is.

    Lost ReSpec-verwijzingen op ([[[#anker]]] via xref {anker: tekst}, [[REF]] -> [REF]),
    haalt HTML-tags weg (de inhoud blijft) en zet entiteiten om. Markdown blijft staan.
    """
    tekst = zonder_commentaar(tekst)
    tekst = re.sub(r"\[\[\[#([^\]]+)\]\]\]", lambda m: xref.get(m.group(1), m.group(1)), tekst)
    tekst = re.sub(r"\[\[!?([^\]]+)\]\]", r"[\1]", tekst)
    tekst = re.sub(r"</dfn>\s*", "</dfn> — ", tekst)  # gedefinieerde term — definitie
    tekst = re.sub(r"</?[a-zA-Z][^>]*>", "", tekst)
    tekst = html.unescape(tekst).replace("\xa0", " ")
    tekst = "\n".join(r.rstrip() for r in tekst.split("\n"))
    return re.sub(r"\n{3,}", "\n\n", tekst).strip()


def zonder_commentaar(tekst):
    """Vervangt HTML-commentaar door lege regels; regelnummers blijven gelijk."""
    return re.sub(r"<!--.*?-->", lambda m: "\n" * m.group(0).count("\n"), tekst, flags=re.S)


def _koppen(tekst):
    """Geeft (regelindex, niveau, titel) van alle koppen buiten codeblokken."""
    binnen = False
    for i, r in enumerate(tekst.split("\n")):
        if r.lstrip().startswith("```"):
            binnen = not binnen
            continue
        if binnen:
            continue
        m = KOP.match(r)
        if m:
            yield i, len(m.group(1)), m.group(2).strip()


def _secties(bestand, tekst, prefix, basisniveau, teller_start):
    """Nummert de koppen in één bestand. prefix '' + basisniveau 1 voor een hoofdstuk."""
    tekst = zonder_commentaar(tekst)
    regels = tekst.split("\n")
    koppen = list(_koppen(tekst))
    if basisniveau is None:  # bijlage: niveau van de eerste kop
        basisniveau = koppen[0][1]
    teller = list(teller_start)
    res = []
    for k, (i, niveau, titel) in enumerate(koppen):
        diepte = niveau - basisniveau  # 0 = kop van het bestand zelf
        if diepte < 0:
            continue
        teller = teller[: len(teller_start) + diepte]
        if diepte == 0:
            nr_delen = list(teller_start)
        else:
            while len(teller) < len(teller_start) + diepte:
                teller.append(0)
            teller[-1] += 1
            nr_delen = teller
        einde = koppen[k + 1][0] if k + 1 < len(koppen) else len(regels)
        res.append({
            "nr": ".".join(str(x) for x in nr_delen),
            "titel": schoon_titel(titel),
            "anker": anker(schoon_titel(titel)),
            "bestand": bestand,
            "tekst": "\n".join(regels[i + 1: einde]).strip(),
        })
        teller = list(nr_delen)
    return res


def _bestand_secties(bestand, netwerk=True):
    """Secties van één bronbestand, genummerd zoals in de gepubliceerde versie."""
    for b, nr, niveau in HOOFDSTUKKEN:
        if b == bestand:
            return _secties(bestand, haal(bestand, netwerk), "", niveau, [int(nr)])
    j = BIJLAGEN.index(bestand) + 1
    return _secties(bestand, haal(bestand, netwerk), "", None, [int(BIJLAGEN_NR), j])


def _vaste_secties():
    return [
        {"nr": BIJLAGEN_NR, "titel": "Bijlagen", "anker": "bijlagen", "bestand": None, "tekst": ""},
        # ReSpec voegt na de bijlagen de sectie Conformiteit toe (id 'conformance').
        {"nr": CONFORMITEIT_NR, "titel": "Conformiteit", "anker": "conformance", "bestand": None,
         "tekst": CONFORMITEIT_TEKST},
    ]


def alle_paragrafen(netwerk=True, bestanden=None):
    """{nr: {nr, titel, anker, bestand, tekst}}; met bestanden alleen uit die bronbestanden.

    Ankers worden altijd over heel MIM bepaald (ReSpec nummert dubbele ankers door), dus
    zonder 'bestanden' is netwerk of een volledige cache nodig. Met 'bestanden' kloppen
    ankers niet altijd; gebruik daarvoor data/paragrafen.json.
    """
    alle = [b for b, _, _ in HOOFDSTUKKEN] + BIJLAGEN
    res = {s["nr"]: dict(s) for s in _vaste_secties()}
    expliciet = set()  # ids die in de bron al vastliggen (figuren e.d.); ReSpec ontwijkt die
    for bestand in alle:
        if bestanden is not None and bestand not in bestanden:
            continue
        expliciet |= set(re.findall(r'\bid="([^"]+)"', zonder_commentaar(haal(bestand, netwerk))))
        for s in _bestand_secties(bestand, netwerk):
            res[s["nr"]] = s
    gezien = {a: 0 for a in expliciet}
    for s in sorted(res.values(), key=lambda s: _sorteer(s["nr"])):
        a = s["anker"]
        if a in gezien:  # ReSpec: tweede gelijke anker krijgt -0, derde -1, ...
            s["anker"] = f"{a}-{gezien[a]}"
            gezien[a] += 1
        else:
            gezien[a] = 0
    return res


def index(netwerk=True):
    """Compacte index zonder tekst, voor data/paragrafen.json."""
    return [{k: s[k] for k in ("nr", "titel", "anker")}
            for s in sorted(alle_paragrafen(netwerk).values(), key=lambda s: _sorteer(s["nr"]))]


def bestand_van(nr):
    """Het bronbestand waar paragraaf nr in staat, of None (6 Bijlagen, 7 Conformiteit)."""
    delen = nr.split(".")
    for bestand, h, _ in HOOFDSTUKKEN:
        if delen[0] == h:
            return bestand
    if delen[0] == BIJLAGEN_NR and len(delen) > 1:
        return BIJLAGEN[int(delen[1]) - 1]
    return None


def _sorteer(nr):
    return [int(x) for x in nr.split(".")]


def url(nr_of_anker):
    return PUBLICATIE + "#" + nr_of_anker


def raw_url(bestand):
    return RAW + bestand

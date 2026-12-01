"""Gedeelde hulp voor de controles in tools/mim/: welke skills, en hun scripts laden."""
import importlib.util
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Skills met de MIM-kennisbank. Hun gedeelde bestanden moeten gelijk blijven
# (check_kennisbank.py controleert dat); alleen deze bestanden mogen verschillen.
SKILLS = ("mim-kennis", "mim-combi")
EIGEN = {"SKILL.md", "LEESMIJ.md"}


def gekozen(argv):
    """De skills uit de argumenten (mapnamen), of alle."""
    namen = [a for a in argv if not a.startswith("--")] or list(SKILLS)
    for n in namen:
        if n not in SKILLS:
            sys.exit(f"Onbekende skill '{n}'; kies uit {', '.join(SKILLS)}.")
    return namen


def pad(skill, *delen):
    return os.path.join(REPO, skill, *delen)


def laad(skill, module):
    """Laadt scripts/<module>.py van een skill als zelfstandige module."""
    scripts = pad(skill, "scripts")
    if scripts not in sys.path:
        sys.path.insert(0, scripts)  # mim.py importeert mim_bron
    spec = importlib.util.spec_from_file_location(f"{module}__{skill.replace('-', '_')}",
                                                  os.path.join(scripts, module + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

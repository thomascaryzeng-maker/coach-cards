#!/usr/bin/env python3
"""Shared loading + vocabulary for coach-cards.

Every script goes through here so that "what is a valid muscle group" or
"where does the library live" has exactly one answer.

Python 3.9+ (macOS system python3 ships PyYAML; homebrew python does not).
"""
import sys
from pathlib import Path

try:
    import yaml
except ImportError:  # pragma: no cover - environment guidance, not logic
    sys.stderr.write(
        "coach-cards needs PyYAML.\n"
        "  pip3 install pyyaml\n"
        "or run with macOS system python, which bundles it:\n"
        "  /usr/bin/python3 scripts/lint.py ...\n"
    )
    sys.exit(3)

ROOT = Path(__file__).resolve().parent.parent
LIBRARY = ROOT / "library"
EXERCISE_DIR = LIBRARY / "exercises"

# Muscle vocabulary. Weekly set counting is only meaningful if every exercise
# maps onto the same fixed list, so this is a closed set - lint rejects anything
# outside it rather than silently dropping the volume from the tally.
MUSCLES = [
    "chest", "back", "lats", "traps", "delts_front", "delts_side", "delts_rear",
    "biceps", "triceps", "forearms", "quads", "hamstrings", "glutes", "calves",
    "core", "adductors", "abductors", "neck",
]

ENVIRONMENTS = ["gym", "home_dumbbell", "bodyweight"]
SLOTS = ["warmup", "main", "compound", "isolation", "core"]
TIERS = [40, 60, 90]
MEDIA_KINDS = ["video", "gif", "same_as", "none"]
LOCALES = ["en", "zh"]
UNITS = ["kg", "lb"]
EXPERIENCE = ["novice", "intermediate", "advanced"]

# A profile may only be turned into a plan when every one of these is present
# and explicitly False. Missing means unasked, and unasked is treated as a hit:
# the interview is the only place these questions get asked, so a gap here is a
# gap in screening, not a reason to proceed.
RED_LINE_FIELDS = [
    "chest_pain",            # chest pain / pressure during or after exertion
    "dizziness",             # fainting, blackouts, unexplained dizziness
    "acute_injury",          # injury within ~6 weeks, or swelling/locking/giving way
    "night_pain",            # pain that wakes you at night, or unremitting rest pain
    "clinician_restriction",  # a clinician has told you not to exercise
]


def load_yaml(path):
    """Read one YAML file. Missing/!dict-or-list files are the caller's problem."""
    with open(path, "r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def load_library():
    """Return (exercises_by_id, constraints_by_id, contraindications_by_tag).

    Exercises are split across library/exercises/*.yaml purely for authoring
    comfort; ids share one namespace and duplicates are a lint error.
    """
    exercises, dupes = {}, []
    for path in sorted(EXERCISE_DIR.glob("*.yaml")):
        for entry in load_yaml(path) or []:
            eid = entry.get("id")
            if eid in exercises:
                dupes.append((eid, path.name))
            entry["_file"] = path.name
            exercises[eid] = entry
    constraints = {c["id"]: c for c in load_yaml(LIBRARY / "constraints.yaml") or []}
    contra = {c["tag"]: c for c in load_yaml(LIBRARY / "contraindications.yaml") or []}
    return exercises, constraints, contra, dupes


def text(field, locale, fallback="en"):
    """Pull a localised string/list out of a {en: ..., zh: ...} block.

    Falls back to English so a half-translated library still builds a usable
    page instead of rendering blanks.
    """
    if field is None:
        return None
    if not isinstance(field, dict):
        return field
    return field.get(locale) or field.get(fallback)

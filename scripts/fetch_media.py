#!/usr/bin/env python3
"""Fetch exercise animations to media/gif/ (optional, never committed).

  python3 scripts/fetch_media.py            # fetch everything the library asks for
  python3 scripts/fetch_media.py --list     # show what would be fetched

The animations belong to Gym visual (gymvisual.com) and are redistributed in the
exercises-dataset project with the rights holder's permission, at 180x180, with
attribution required. Downloading them here is for your own use: cloning a repo
is not a licence, and these files must never be committed anywhere.

Read references/media.md before adding a GIF to the library - a text-only match
between a dataset entry and an exercise is not verification, and the linter will
ask you for two things you saw in the frames.
"""
import argparse
import json
import sys
import urllib.request
from pathlib import Path

from coachlib import ROOT, load_library

DATASET = "https://raw.githubusercontent.com/hasaneyldrm/exercises-dataset/main"
GIF_DIR = ROOT / "media" / "gif"


def wanted(exercises):
    """dataset_id -> exercise_id, for every library entry asking for a GIF."""
    out = {}
    for eid, ex in sorted(exercises.items()):
        media = ex.get("media") or {}
        if media.get("kind") == "gif" and media.get("dataset_id"):
            out[str(media["dataset_id"])] = eid
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--list", action="store_true", help="show what would be fetched")
    args = ap.parse_args()

    exercises, _, _, _ = load_library()
    targets = wanted(exercises)
    if not targets:
        print("No library entry uses kind: gif. Nothing to fetch.")
        print("Cards will show video search links, which is the default.")
        return 0

    if args.list:
        for dsid, eid in sorted(targets.items()):
            print("%s <- dataset %s" % (eid, dsid))
        return 0

    GIF_DIR.mkdir(parents=True, exist_ok=True)
    fetched = skipped = failed = 0
    for dsid, eid in sorted(targets.items()):
        dest = GIF_DIR / ("%s.gif" % eid)
        if dest.exists():
            skipped += 1
            continue
        url = "%s/images/%s.gif" % (DATASET, dsid)
        try:
            with urllib.request.urlopen(url, timeout=30) as resp:
                dest.write_bytes(resp.read())
            print("ok:   %s" % dest.name)
            fetched += 1
        except Exception as exc:  # network, 404, anything - keep going
            print("FAIL: %s (%s): %s" % (eid, url, exc))
            failed += 1

    print("\n%d fetched, %d already present, %d failed" % (fetched, skipped, failed))
    print("Files live in media/gif/ and are gitignored. Attribution renders in "
          "the page footer automatically.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

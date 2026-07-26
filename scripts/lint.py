#!/usr/bin/env python3
"""Validate a coach-cards library, profile and plan.

Usage:
  python3 scripts/lint.py --library
  python3 scripts/lint.py --profile profile.yaml
  python3 scripts/lint.py --profile profile.yaml --plan plan.yaml

Exit codes:
  0  everything passed
  1  validation failed
  2  the profile hit a medical red line - generation must stop and the user
     should be pointed at a clinician
  3  environment problem (PyYAML missing)

The plan is written by a model, so this file is where the programme rules stop
being prose and become enforceable: weekly sets per muscle, weekly frequency,
exercise ordering, tier coverage, and zero contraindication hits.
"""
import argparse
import sys

from coachlib import (EXPERIENCE, ENVIRONMENTS, LOCALES, MEDIA_KINDS, MUSCLES,
                      RED_LINE_FIELDS, SLOTS, TIERS, UNITS, load_library,
                      load_yaml)

# Weekly set landing zones. Below the floor is under-dosing, above the ceiling
# buys little and costs recovery; priority muscles are allowed the upper band.
SETS_MIN, SETS_MAX, SETS_MAX_PRIORITY = 10, 16, 20
MIN_WEEKLY_FREQUENCY = 2

# Tagging a movement as stressful to a joint obliges it to carry the matching
# constraint, so the card that shows the movement also shows the limit.
STRESS_CONSTRAINT = {
    "shoulder_stress": "shoulder.",
    "overhead": "shoulder.",
    "behind_neck": "shoulder.",
    "lumbar_stress": "lumbar.",
    "lumbar_flexion_loaded": "lumbar.",
    "spinal_rotation": "lumbar.",
    "knee_stress": "knee.",
    "deep_knee_flexion": "knee.",
    "wrist_extension_loaded": "wrist.",
    "elbow_stress": "elbow.",
    "neck_stress": "neck.",
    "hip_flexion_deep": "hip.",
}


class Report(object):
    def __init__(self):
        self.fails = []
        self.warns = []

    def fail(self, where, msg):
        self.fails.append("FAIL: [%s] %s" % (where, msg))

    def warn(self, where, msg):
        self.warns.append("WARN: [%s] %s" % (where, msg))

    def flush(self):
        for line in self.warns:
            print(line)
        for line in self.fails:
            print(line)
        print("== Result: %s ==" % ("FAIL" if self.fails else "PASS"))
        return 1 if self.fails else 0


def _bilingual(rep, where, field, name, required_locale="en"):
    """A translatable field must be a {en:..., zh:...} block with en filled in."""
    if not isinstance(field, dict) or not set(field).issubset(set(LOCALES)):
        rep.fail(where, "%s must be a mapping of %s" % (name, "/".join(LOCALES)))
        return
    if not field.get(required_locale):
        rep.fail(where, "%s is missing '%s'" % (name, required_locale))
    for loc in LOCALES:
        if loc != required_locale and not field.get(loc):
            rep.warn(where, "%s has no '%s' translation yet" % (name, loc))


def lint_library(rep, exercises, constraints, contra, dupes):
    for eid, fname in dupes:
        rep.fail(fname, "duplicate exercise id: %s" % eid)

    for eid, ex in sorted(exercises.items()):
        where = "%s:%s" % (ex.get("_file", "?"), eid)

        # L1 - the coaching content that makes a card better than a list.
        for key in ("name", "one_liner"):
            _bilingual(rep, where, ex.get(key), key)
        for key in ("how_to", "cues_good"):
            block = ex.get(key)
            _bilingual(rep, where, block, key)
            if isinstance(block, dict) and block.get("en") is not None \
                    and not isinstance(block.get("en"), list):
                rep.fail(where, "%s.en must be a list of steps" % key)

        flags = ex.get("red_flags") or []
        if not flags:
            rep.fail(where, "no red_flags - a card without them cannot stand in "
                            "for a coach and must not ship")
        for i, flag in enumerate(flags):
            if not isinstance(flag, dict) or "signal" not in flag or "action" not in flag:
                rep.fail(where, "red_flags[%d] needs both signal and action "
                                "('knee hurts = bad' is useless; "
                                "'knee hurts -> cut depth, drop load' is not)" % i)
                continue
            _bilingual(rep, where, flag["signal"], "red_flags[%d].signal" % i)
            _bilingual(rep, where, flag["action"], "red_flags[%d].action" % i)

        # L3 - constraint references must resolve.
        for cid in ex.get("constraints") or []:
            if cid not in constraints:
                rep.fail(where, "references unknown constraint id: %s" % cid)

        # L5 - muscles drive volume maths, so they must be a closed vocabulary.
        muscles = ex.get("muscles") or {}
        if not muscles.get("primary"):
            rep.fail(where, "muscles.primary is empty - weekly volume cannot be counted")
        for group in ("primary", "secondary"):
            for m in muscles.get(group) or []:
                if m not in MUSCLES:
                    rep.fail(where, "unknown muscle in %s: %s" % (group, m))

        envs = ex.get("environments") or []
        if not envs:
            rep.fail(where, "environments is empty")
        for env in envs:
            if env not in ENVIRONMENTS:
                rep.fail(where, "unknown environment: %s" % env)
        if ex.get("slot") not in SLOTS:
            rep.fail(where, "slot must be one of %s, got %r" % (SLOTS, ex.get("slot")))
        if ex.get("source") not in ("authored", "ai_generated_unreviewed"):
            rep.fail(where, "source must be 'authored' or 'ai_generated_unreviewed'")

        # An exercise that stresses a joint must say how to keep that joint out
        # of trouble. Caught here rather than at plan time so the library is
        # sound before anyone builds on it.
        refs = ex.get("constraints") or []
        for stress_tag, prefix in STRESS_CONSTRAINT.items():
            if stress_tag in (ex.get("tags") or []) and \
                    not any(c.startswith(prefix) for c in refs):
                rep.fail(where, "tagged %s but references no %s* constraint"
                         % (stress_tag, prefix))

        lint_media(rep, where, ex, exercises)

    for tag, entry in sorted(contra.items()):
        where = "contraindications:%s" % tag
        _bilingual(rep, where, entry.get("label"), "label")
        for eid in entry.get("exclude_ids") or []:
            if eid not in exercises:
                rep.fail(where, "exclude_ids references unknown exercise: %s" % eid)
        for src, dst in (entry.get("replace") or {}).items():
            for eid in (src, dst):
                if eid not in exercises:
                    rep.fail(where, "replace references unknown exercise: %s" % eid)
        for i, limit in enumerate(entry.get("limits") or []):
            _bilingual(rep, where, limit, "limits[%d]" % i)


def lint_media(rep, where, ex, exercises):
    """L4 - media rules. Default is a video search link; GIFs carry a licence
    and a verification burden, so they are held to a stricter bar."""
    media = ex.get("media") or {}
    kind = media.get("kind")
    if kind not in MEDIA_KINDS:
        rep.fail(where, "media.kind must be one of %s, got %r" % (MEDIA_KINDS, kind))
    elif kind == "video":
        if not str(media.get("url", "")).startswith("https://"):
            rep.fail(where, "media.url must be https://")
    elif kind == "gif":
        if media.get("match") not in ("exact", "equivalent"):
            rep.fail(where, "gif media needs match: exact | equivalent")
        if media.get("match") == "equivalent" and not media.get("match_note"):
            rep.fail(where, "match: equivalent needs match_note explaining the difference")
        ver = media.get("verification") or {}
        if len(ver.get("cues") or []) < 2:
            rep.fail(where, "gif needs verification.cues >= 2 - if you cannot name "
                            "two things you saw in the frames, you did not check it")
        if not ver.get("checked_on"):
            rep.fail(where, "gif needs verification.checked_on")
    elif kind == "same_as":
        if media.get("ref") not in exercises:
            rep.fail(where, "same_as.ref points at unknown exercise: %r" % media.get("ref"))
    elif kind == "none":
        if not media.get("none_reason"):
            rep.fail(where, "media.kind: none needs none_reason")


RED_LINE_MESSAGE = """
STOP - this profile hit a medical red line.

Do not generate a training plan. The honest answer here is a clinician, not a
web page: what you described (see the flagged items above) needs a person who
can examine you. Come back once you have been assessed and cleared, and say
what you were told to avoid - that goes straight into the plan.
"""


def check_red_lines(profile):
    """L7 - fail closed. A missing answer is an unasked question, and an
    unasked screening question is a gap in screening, not a green light."""
    screen = profile.get("red_line_screen")
    if not isinstance(screen, dict):
        return ["red_line_screen block is missing entirely"]
    hits = []
    for field in RED_LINE_FIELDS:
        if field not in screen:
            hits.append("%s: not asked (treated as a hit)" % field)
        elif screen[field] is not False:
            hits.append("%s: %r" % (field, screen[field]))
    return hits


def lint_profile(rep, profile, contra):
    """L6 - shape of the interview output."""
    where = "profile"
    if profile.get("locale") not in LOCALES:
        rep.fail(where, "locale must be one of %s" % LOCALES)
    if profile.get("units") not in UNITS:
        rep.fail(where, "units must be one of %s" % UNITS)
    if not profile.get("goals"):
        rep.fail(where, "goals is empty - the first entry is the primary goal")
    if profile.get("experience") not in EXPERIENCE:
        rep.fail(where, "experience must be one of %s" % EXPERIENCE)

    freq = profile.get("frequency")
    if not isinstance(freq, int) or not 1 <= freq <= 7:
        rep.fail(where, "frequency must be an integer 1-7 (training days per week)")
    minutes = profile.get("session_minutes")
    if not isinstance(minutes, int) or minutes < 20:
        rep.fail(where, "session_minutes must be an integer >= 20")

    if profile.get("environment") not in ENVIRONMENTS:
        rep.fail(where, "environment must be one of %s" % ENVIRONMENTS)
    for m in profile.get("priority_muscles") or []:
        if m not in MUSCLES:
            rep.fail(where, "unknown priority muscle: %s" % m)

    for i, inj in enumerate(profile.get("injuries") or []):
        tag = (inj or {}).get("tag")
        if tag not in contra:
            rep.fail(where, "injuries[%d].tag %r has no contraindication mapping - "
                            "add one to library/contraindications.yaml before "
                            "planning around it" % (i, tag))


def lint_plan_shape(rep, plan, profile, exercises):
    """L8, L13, L15 - references, tiers, units, hard stops, dislikes."""
    if plan.get("units") != profile.get("units"):
        rep.fail("plan", "units %r disagree with the profile's %r - one page, one "
                         "unit, or you will load the wrong bar"
                 % (plan.get("units"), profile.get("units")))
    if plan.get("locale") != profile.get("locale"):
        rep.fail("plan", "locale disagrees with the profile")

    dislikes = set(profile.get("dislikes") or [])
    for session in plan.get("sessions") or []:
        where = "plan:%s" % session.get("id")
        items = session.get("items") or []
        if not items:
            rep.fail(where, "session has no items")
        tiers_used = set()
        for item in items:
            ref = item.get("ref")
            if ref not in exercises:
                rep.fail(where, "unknown exercise ref: %r" % ref)
            if ref in dislikes:
                rep.fail(where, "%s is on the profile's dislikes list - an exercise "
                                "they hate is an exercise they skip" % ref)
            tier = item.get("tier")
            if tier not in TIERS:
                rep.fail(where, "%s: tier must be one of %s, got %r" % (ref, TIERS, tier))
            else:
                tiers_used.add(tier)
            if item.get("slot") not in SLOTS:
                rep.fail(where, "%s: slot must be one of %s" % (ref, SLOTS))
            if not isinstance(item.get("sets"), int) or item["sets"] < 1:
                rep.fail(where, "%s: sets must be a positive integer" % ref)
            if not item.get("reps"):
                rep.fail(where, "%s: reps is required" % ref)
            load = item.get("load")
            if load is not None and not isinstance(load, (int, float)):
                rep.fail(where, "%s: load must be a bare number - the unit is global "
                                "(plan.units), never written per item" % ref)

        # L13 - if a session can run long, the cut must be decided in advance.
        # Deciding what to drop at minute 50, tired, is how sessions get skipped.
        if tiers_used & {60, 90}:
            stops = session.get("hard_stop") or {}
            for tier in sorted(tiers_used & {60, 90}):
                if not stops.get(tier) and not stops.get(str(tier)):
                    rep.fail(where, "tier %d is used but hard_stop has no entry for "
                                    "it" % tier)


def lint_plan_order(rep, plan):
    """L9 - warmup -> main -> compound -> isolation -> core, monotonically.

    One documented exception per session is allowed: a goal-priority lift may
    jump the queue. It has to be declared, so the plan stays consistent with
    its own stated rule rather than quietly drifting.
    """
    rank = {slot: i for i, slot in enumerate(SLOTS)}
    for session in plan.get("sessions") or []:
        where = "plan:%s" % session.get("id")
        items = session.get("items") or []
        exc = session.get("order_exception")
        exc_ref = None
        if exc:
            exc_ref = exc.get("item")
            if not exc.get("reason"):
                rep.fail(where, "order_exception needs a reason")
            if exc_ref not in [i.get("ref") for i in items]:
                rep.fail(where, "order_exception.item %r is not in this session" % exc_ref)

        prev = None
        for item in items:
            slot = rank.get(item.get("slot"))
            if slot is None:
                continue
            if prev is not None and slot < prev and item.get("ref") != exc_ref:
                rep.fail(where, "%s breaks the ordering rule (warmup -> main -> "
                                "compound -> isolation -> core) and is not the "
                                "declared order_exception" % item.get("ref"))
            prev = max(prev, slot) if prev is not None else slot


def lint_plan_volume(rep, plan, profile, exercises):
    """L10, L11 - the dose-response rules, counted rather than asserted.

    A set counts fully for each primary muscle and half for each secondary one;
    that is the convention the set ranges below were derived under, so mixing
    conventions would move the goalposts.
    """
    priority = set(profile.get("priority_muscles") or [])
    weekly = dict((m, 0.0) for m in MUSCLES)
    direct = dict((m, 0.0) for m in MUSCLES)
    days = dict((m, set()) for m in MUSCLES)

    for session in plan.get("sessions") or []:
        for item in session.get("items") or []:
            ex = exercises.get(item.get("ref"))
            if not ex or not isinstance(item.get("sets"), int):
                continue
            if item.get("slot") in ("warmup",):
                continue  # warmups are not a training stimulus, do not bank them
            muscles = ex.get("muscles") or {}
            for m in muscles.get("primary") or []:
                weekly[m] = weekly.get(m, 0) + item["sets"]
                direct[m] = direct.get(m, 0) + item["sets"]
                days.setdefault(m, set()).add(session.get("id"))
            for m in muscles.get("secondary") or []:
                weekly[m] = weekly.get(m, 0) + item["sets"] * 0.5
                days.setdefault(m, set()).add(session.get("id"))

    for muscle, sets in sorted(weekly.items()):
        if sets <= 0:
            continue
        is_direct = direct.get(muscle, 0) > 0
        ceiling = SETS_MAX_PRIORITY if muscle in priority else SETS_MAX
        if sets > ceiling:
            rep.fail("plan:volume", "%s gets %.1f weekly sets, above the %d-set "
                                    "ceiling%s - past this you are buying fatigue, "
                                    "not growth"
                     % (muscle, sets, ceiling,
                        " for a priority muscle" if muscle in priority else ""))
        elif sets < SETS_MIN and is_direct:
            # A priority muscle under the floor contradicts the profile, so that
            # is a failure. Elsewhere it is a warning: two 45-minute sessions
            # cannot put ten sets on everything, and refusing to build a plan for
            # that person would be the linter picking a fight with reality.
            if muscle in priority:
                rep.fail("plan:volume", "%s is a priority muscle but gets only %.1f "
                                        "weekly sets, below the %d-set floor"
                         % (muscle, sets, SETS_MIN))
            else:
                rep.warn("plan:volume", "%s gets %.1f weekly sets, below the %d-set "
                                        "floor - expect maintenance, not growth"
                         % (muscle, sets, SETS_MIN))
        # Frequency applies to muscles the plan trains on purpose. Incidental
        # secondary work does not owe anyone a second session.
        if is_direct and len(days.get(muscle, ())) < MIN_WEEKLY_FREQUENCY:
            rep.fail("plan:volume", "%s is trained on %d day(s); a muscle you train "
                                    "directly needs >= %d sessions per week"
                     % (muscle, len(days.get(muscle, ())), MIN_WEEKLY_FREQUENCY))


def lint_plan_tiers(rep, plan, exercises):
    """L12 - the 40-minute tier is the floor, not a sampler.

    On a bad day the user picks 40 and does exactly what is shown. That subset
    has to be a defensible session on its own: the main lift, something that
    pulls, and the core finisher.
    """
    for session in plan.get("sessions") or []:
        where = "plan:%s" % session.get("id")
        items = session.get("items") or []
        if not any(i.get("tier") == 40 for i in items):
            rep.fail(where, "no tier-40 items - there is nothing to fall back on")
            continue
        floor = [i for i in items if i.get("tier") == 40]
        slots = set(i.get("slot") for i in floor)
        if "main" not in slots:
            rep.fail(where, "tier 40 has no 'main' item")
        if "core" not in slots:
            rep.fail(where, "tier 40 has no 'core' item")
        pulls = [i for i in floor
                 if "pull" in (exercises.get(i.get("ref"), {}).get("tags") or [])]
        if not pulls and any("pull" in (exercises.get(i.get("ref"), {}).get("tags") or [])
                             for i in items):
            rep.fail(where, "tier 40 drops every pulling movement while the session "
                            "has one - the floor keeps a pull")


def lint_plan_contraindications(rep, plan, profile, exercises, contra):
    """L14 - zero tolerance. This is the whole reason the interview asks."""
    for inj in profile.get("injuries") or []:
        tag = (inj or {}).get("tag")
        entry = contra.get(tag)
        if not entry:
            continue
        banned_ids = set(entry.get("exclude_ids") or [])
        banned_tags = set(entry.get("exclude_tags") or [])
        prefixes = entry.get("require_constraints") or []
        watch_tags = set(entry.get("watch_tags") or [])
        for session in plan.get("sessions") or []:
            where = "plan:%s" % session.get("id")
            for item in session.get("items") or []:
                ref = item.get("ref")
                ex = exercises.get(ref)
                if not ex:
                    continue
                tags = set(ex.get("tags") or [])
                if ref in banned_ids:
                    rep.fail(where, "%s is excluded for %s" % (ref, tag))
                hit = tags & banned_tags
                if hit:
                    rep.fail(where, "%s carries %s, excluded for %s"
                             % (ref, sorted(hit), tag))
                # An exercise that stresses the injured area must carry the
                # matching limit text, or the card shows a movement with no
                # mention of the one thing that makes it risky for this user.
                if tags & watch_tags:
                    refs = ex.get("constraints") or []
                    for prefix in prefixes:
                        if not any(c.startswith(prefix) for c in refs):
                            rep.fail(where, "%s stresses the %s area but references no "
                                            "%s* constraint" % (ref, tag, prefix))


def lint_shipped_fixture(rep, plan, exercises):
    """L16 - the plans this repo ships are its worked examples. They may only
    use exercises a human has actually read."""
    for session in plan.get("sessions") or []:
        for item in session.get("items") or []:
            ex = exercises.get(item.get("ref")) or {}
            if ex.get("source") == "ai_generated_unreviewed":
                rep.fail("fixture:%s" % session.get("id"),
                         "%s is ai_generated_unreviewed and cannot appear in a "
                         "shipped fixture plan" % item.get("ref"))


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--library", action="store_true", help="validate the exercise library")
    ap.add_argument("--profile", help="path to a profile.yaml")
    ap.add_argument("--plan", help="path to a plan.yaml (needs --profile)")
    args = ap.parse_args()

    if not (args.library or args.profile):
        ap.error("nothing to check: pass --library and/or --profile")
    if args.plan and not args.profile:
        ap.error("--plan needs --profile: half the plan rules are profile-relative")

    rep = Report()
    exercises, constraints, contra, dupes = load_library()
    print("== library: %d exercises, %d constraints, %d contraindication tags =="
          % (len(exercises), len(constraints), len(contra)))

    if args.library:
        lint_library(rep, exercises, constraints, contra, dupes)

    profile = None
    if args.profile:
        profile = load_yaml(args.profile)
        hits = check_red_lines(profile)
        if hits:
            print("== red-line screen ==")
            for hit in hits:
                print("  RED LINE: %s" % hit)
            print(RED_LINE_MESSAGE)
            return 2
        lint_profile(rep, profile, contra)

    if args.plan:
        plan = load_yaml(args.plan)
        lint_plan_shape(rep, plan, profile, exercises)
        lint_plan_order(rep, plan)
        lint_plan_volume(rep, plan, profile, exercises)
        lint_plan_tiers(rep, plan, exercises)
        lint_plan_contraindications(rep, plan, profile, exercises, contra)
        if "fixtures/" in args.plan.replace("\\", "/"):
            lint_shipped_fixture(rep, plan, exercises)

    return rep.flush()


if __name__ == "__main__":
    sys.exit(main())

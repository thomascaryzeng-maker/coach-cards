#!/usr/bin/env python3
"""Render a plan into one self-contained HTML page.

Usage:
  python3 scripts/build.py --profile profile.yaml --plan plan.yaml \
      [--out build/coach.html] [--gif-dir media/gif]

plan.yaml is the single source of truth. Never hand-edit the generated HTML:
the next build overwrites it and your edit is gone.

The page is deliberately one file with no external requests - it has to work on
a gym floor with one bar of signal, or none.
"""
import argparse
import base64
import datetime
import hashlib
import html
import re
import sys
from pathlib import Path

from coachlib import ROOT, load_library, load_yaml, text

TEMPLATES = ROOT / "templates"

# Load steps the buttons offer, per unit. Two increments cover both the small
# jump on an isolation lift and the honest jump on a big one.
UNIT_STEPS = {"kg": ("1", "2.5"), "lb": ("2.5", "5")}


def esc(value):
    return html.escape(str(value))


def render_dose(item, unit):
    """'4 x 8-12 - 35kg' - the numbers you need mid-set, nothing else."""
    bits = ["%s x %s" % (item.get("sets"), item.get("reps"))]
    if item.get("load") is not None:
        bits.append("%g%s" % (item["load"], unit))
    if item.get("rir"):
        bits.append(esc(item["rir"]))
    return " · ".join(bits)


def render_card(idx, item, ex, constraints, strings, locale, unit, gif_ids):
    out = ['<article class="card" id="c%d" data-ex="%s"%s%s>'
           % (idx, esc(item["ref"]),
              ' data-tier="%d"' % item["tier"] if item.get("tier") else "",
              ' data-log="1"' if "loaded" in (ex.get("tags") or []) else "")]
    tier_badge = ""
    if item.get("tier"):
        tier_badge = '<span class="tier">%s</span>' % esc(
            strings["tier_badge"].replace("{tier}", str(item["tier"])))
    out.append('<div class="chead"><span class="num">%d</span><h3>%s</h3>%s</div>'
               % (idx, esc(text(ex.get("name"), locale)), tier_badge))

    dose = render_dose(item, unit)
    rest = item.get("rest_sec") or ex.get("rest_sec")
    timer = ""
    if rest:
        timer = ' <button class="timer" data-rest="%d">%s</button>' % (
            rest, esc(strings["timer_button"].replace("{sec}", str(rest))))
    out.append('<div class="dose">%s%s</div>' % (esc(dose), timer))

    one = text(ex.get("one_liner"), locale)
    if one:
        out.append('<div class="one">%s</div>' % esc(one))

    for flag in ex.get("red_flags") or []:
        out.append('<div class="band red">%s → %s</div>'
                   % (esc(text(flag["signal"], locale)),
                      esc(text(flag["action"], locale))))
    for cid in ex.get("constraints") or []:
        con = constraints.get(cid)
        if con:
            out.append('<div class="band warn">%s</div>'
                       % esc(text(con.get("text"), locale)))

    out.append(render_media(ex, strings, locale, gif_ids))
    out.append(render_details(ex, strings, locale))
    out.append("</article>")
    return "".join(out)


def render_media(ex, strings, locale, gif_ids):
    media = ex.get("media") or {}
    kind = media.get("kind")
    if kind == "video":
        label = text(media.get("label"), locale) or strings["media_video"]
        return ('<div class="media"><a class="vidbtn" target="_blank" '
                'rel="noopener" href="%s">%s</a></div>'
                % (esc(media["url"]), esc(label)))
    if kind == "gif" and ex["id"] in gif_ids:
        return ('<div class="media"><button class="gifbtn" data-gif="%s">%s</button></div>'
                % (esc(ex["id"]), esc(strings["media_gif"])))
    if kind == "same_as" and media.get("ref") in gif_ids:
        return ('<div class="media"><button class="gifbtn" data-gif="%s">%s</button></div>'
                % (esc(media["ref"]), esc(strings["media_gif"])))
    if kind == "none" and media.get("none_reason"):
        return '<div class="note">%s</div>' % esc(media["none_reason"])
    return ""


def render_details(ex, strings, locale):
    steps = text(ex.get("how_to"), locale) or []
    cues = text(ex.get("cues_good"), locale) or []
    out = ['<details><summary>%s</summary>' % esc(strings["how_summary"])]
    out.append('<ol class="how">%s</ol>'
               % "".join("<li>%s</li>" % esc(s) for s in steps))
    if cues:
        out.append('<ul class="good">%s</ul>'
                   % "".join("<li>✓ %s</li>" % esc(c) for c in cues))
    out.append("</details>")
    return "".join(out)


def render_session(session, exercises, constraints, strings, locale, unit, gif_ids):
    sid = esc(session["id"])
    out = ['<section class="pane" data-s="%s" hidden>' % sid]
    out.append('<div class="shead"><h2>%s</h2>' % esc(session.get("name", sid)))
    if session.get("subtitle"):
        out.append('<div class="sub">%s</div>' % esc(session["subtitle"]))
    out.append("</div>")

    tiers = sorted(set(i["tier"] for i in session["items"] if i.get("tier")))
    if tiers:
        buttons = "".join(
            '<button class="fbtn" data-t="%d">%s</button>' % (t, esc(strings["tier_%d" % t]))
            for t in (40, 60, 90))
        out.append('<div class="filters" role="group" aria-label="%s">%s</div>'
                   % (esc(strings["tier_aria"]), buttons))

    stops = session.get("hard_stop") or {}
    notes = list(session.get("notes") or [])
    for tier in sorted(stops):
        notes.append("%s: %s" % (strings["tier_%s" % tier], stops[tier]))
    if notes:
        out.append('<ul class="snotes">%s</ul>'
                   % "".join("<li>%s</li>" % esc(n) for n in notes))

    cards, jump = [], []
    for i, item in enumerate(session["items"], 1):
        ex = exercises[item["ref"]]
        cards.append(render_card(i, item, ex, constraints, strings, locale, unit, gif_ids))
        jump.append('<a href="#c%d"%s>%d</a>'
                    % (i, ' data-tier="%d"' % item["tier"] if item.get("tier") else "", i))
    out.append('<div class="jump">%s</div>' % "".join(jump))
    out.extend(cards)
    out.append("</section>")
    return "".join(out)


def render_limits(profile, contra, strings, locale):
    """The always-visible constraint banner.

    In the personal version this was hardcoded. Here it is derived from the
    profile's injuries, which means a user with no injuries gets no banner at
    all rather than someone else's rules.
    """
    lines = []
    for inj in profile.get("injuries") or []:
        entry = contra.get((inj or {}).get("tag"))
        if not entry:
            continue
        label = text(entry.get("label"), locale)
        for limit in entry.get("limits") or []:
            lines.append("<b>%s</b>: %s" % (esc(label), esc(text(limit, locale))))
    if not lines:
        return ""
    return ('<div class="limits"><b>%s</b><br>%s</div>'
            % (esc(strings["limits_title"]), "<br>".join(lines)))


def collect_gifs(plan, exercises, gif_dir):
    """GIFs are optional and never live in this repo. Only files the user has
    actually fetched get embedded; everything else silently stays a video link."""
    if not gif_dir or not gif_dir.is_dir():
        return {}, set()
    wanted = set()
    for session in plan.get("sessions") or []:
        for item in session.get("items") or []:
            ex = exercises.get(item["ref"]) or {}
            media = ex.get("media") or {}
            if media.get("kind") == "gif":
                wanted.add(ex["id"])
            elif media.get("kind") == "same_as":
                wanted.add(media.get("ref"))
    blobs = {}
    for eid in sorted(x for x in wanted if x):
        path = gif_dir / ("%s.gif" % eid)
        if path.exists():
            blobs[eid] = base64.b64encode(path.read_bytes()).decode("ascii")
    return blobs, set(blobs)


def apply_strings(page, strings, unit):
    """Substitute {{t.key}}, {{unit}} and the load-step placeholders.

    Naive string replacement, same as the reference implementation: no template
    engine to install, and the placeholders are unique by construction.
    """
    small, big = UNIT_STEPS[unit]
    due = (strings["log_due"].replace("{small}", small)
           .replace("{big}", big).replace("{unit}", unit))
    for key, value in strings.items():
        if key == "log_due":
            value = due
        page = page.replace("{{t.%s}}" % key, html.escape(str(value), quote=True))
    page = page.replace("{{unit}}", unit)
    page = page.replace("{{step_small}}", small).replace("{{step_big}}", big)
    left = re.findall(r"\{\{[a-z_.]+\}\}", page)
    if left:
        raise SystemExit("FAIL: unresolved placeholders in template: %s" % sorted(set(left)))
    return page


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--profile", required=True)
    ap.add_argument("--plan", required=True)
    ap.add_argument("--out", default="build/coach.html")
    ap.add_argument("--gif-dir", default="media/gif",
                    help="optional local GIF directory; missing is fine")
    args = ap.parse_args()

    profile = load_yaml(args.profile)
    plan = load_yaml(args.plan)
    exercises, constraints, contra, _ = load_library()
    locale = plan.get("locale") or "en"
    unit = plan.get("units") or "kg"
    if unit not in UNIT_STEPS:
        raise SystemExit("FAIL: unknown unit %r" % unit)
    strings = load_yaml(TEMPLATES / "i18n" / ("%s.yaml" % locale))

    missing = [i["ref"] for s in plan.get("sessions") or []
               for i in s.get("items") or [] if i["ref"] not in exercises]
    if missing:
        raise SystemExit("FAIL: plan references unknown exercises: %s\n"
                         "Run scripts/lint.py first - build does not guess."
                         % sorted(set(missing)))

    gif_dir = Path(args.gif_dir) if args.gif_dir else None
    if gif_dir and not gif_dir.is_absolute():
        gif_dir = Path.cwd() / gif_dir
    blobs, gif_ids = collect_gifs(plan, exercises, gif_dir)

    tabs = "".join('<button class="tab" data-s="%s">%s</button>'
                   % (esc(s["id"]), esc(s.get("name", s["id"])))
                   for s in plan["sessions"])
    panes = "".join(render_session(s, exercises, constraints, strings, locale, unit, gif_ids)
                    for s in plan["sessions"])
    blob_tags = "".join('<script type="text/plain" data-blob="%s">%s</script>' % (k, v)
                        for k, v in sorted(blobs.items()))

    plan_hash = hashlib.sha256(Path(args.plan).read_bytes()).hexdigest()[:7]
    stamp = "%s %s · plan %s" % (strings["built"],
                                 datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
                                 plan_hash)
    attribution = ""
    if blobs:
        attribution = "<br>" + esc(strings["attribution_gif"])

    page = (TEMPLATES / "shell.html").read_text(encoding="utf-8")
    page = (page.replace("<!--TABS-->", tabs)
                .replace("<!--PANES-->", panes)
                .replace("<!--LIMITS-->", render_limits(profile, contra, strings, locale))
                .replace("<!--BLOBS-->", blob_tags)
                .replace("<!--STAMP-->", esc(stamp))
                .replace("<!--ATTRIBUTION-->", attribution))
    page = apply_strings(page, strings, unit)

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page, encoding="utf-8")
    print("wrote %s (%.0f KB, %d sessions, %d GIFs embedded)"
          % (out, out.stat().st_size / 1024.0, len(plan["sessions"]), len(blobs)))
    return 0


if __name__ == "__main__":
    sys.exit(main())

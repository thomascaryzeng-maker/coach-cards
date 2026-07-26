---
name: coach-cards
description: "Use this skill when someone wants a personalised strength training plan, a gym programme, or workout cards for their phone. Triggers include: 'make me a training plan', 'I want to start lifting', 'build me a workout', 'plan around my shoulder injury', 'I only have 3 days a week and some dumbbells', 'exercise cards for my phone', or a request to update an existing plan (new gym, new injury, different schedule). It interviews the user about goals, training history, injuries, time, and equipment, then generates a plan and a single-file offline web page with duration filters, a rest timer, and weight logging. Do NOT use for nutrition, weight-loss diets, physiotherapy or rehabilitation programming, or for interpreting medical symptoms."
license: MIT. See LICENSE
---

# coach-cards

Interview a person, write them a training plan, hand them a web page they can
use on the gym floor.

Three files, in order. Each is generated from the one before it, and the chain
only runs forward:

```
interview -> profile.yaml -> plan.yaml -> build/coach.html
```

## Before you start

- Python 3.9+ with PyYAML. If `import yaml` fails, `pip3 install pyyaml`, or on
  macOS use `/usr/bin/python3`, which bundles it.
- Everything below runs from the repo root.
- Work in the user's language. The page is generated in `zh` or `en` depending
  on `profile.locale`.

## Step 1 - Interview

Read `references/interview.md` and follow it. Six layers, **at most four
questions per batch**, in the user's language.

Layer 3 contains a five-question medical screen. Ask it plainly and wait for
answers - it is not paperwork.

## Step 2 - Red lines

If any screening question is a yes, or goes unanswered: **stop**. Tell the user
directly why, and that this needs someone who can examine them. Do not write a
profile, do not write a plan, do not offer a lighter version instead.

## Step 3 - Write the profile

Write `profile.yaml` (schema in `references/interview.md`), read it back to the
user in plain language, let them correct it, then:

```bash
python3 scripts/lint.py --profile profile.yaml
```

Exit code 2 means a red line. Go back to step 2.

## Step 4 - Write the plan

Read `references/programming.md`. It is the rulebook: split by available days,
weekly sets per muscle, session ordering, the 40/60/90 tiers, hard stops, and
how injuries map to excluded and replaced exercises.

Pick exercises from `library/exercises/*.yaml`, filtered by the user's
environment and equipment. If something they need genuinely is not there, add it
following `references/exercise-authoring.md` and mark it
`source: ai_generated_unreviewed` so it is visibly not human-checked.

Write `plan.yaml`.

## Step 5 - Lint until it passes

```bash
python3 scripts/lint.py --profile profile.yaml --plan plan.yaml
```

This checks weekly sets per muscle (10-16, up to 20 for priority muscles),
weekly frequency (>= 2 per muscle), session ordering, tier-40 completeness, hard
stops, and zero contraindication hits.

**Fix the plan, not the linter.** Every rule is there because the plan quietly
stops working without it.

## Step 6 - Build the page

```bash
python3 scripts/build.py --profile profile.yaml --plan plan.yaml
```

One self-contained HTML file, no external requests, no server. Tell the user
where it is and how to get it onto their home screen (Share -> Add to Home
Screen on iOS, menu -> Add to Home screen on Android).

## Step 7 - Publishing (only if asked)

Read `references/publish.md`, then `bash scripts/publish.sh`. The URL is
permanent by design: once it is a home-screen icon, a new URL means they keep
opening a stale page with nothing to warn them.

## Step 8 - Coming back

Weights changed, an exercise is not working, the schedule moved: **edit
`plan.yaml` and rebuild**. If the person changed - new injury, new gym, new goal
- edit that field in `profile.yaml` first, then adjust the plan.

Never hand-edit `build/coach.html`. The next build overwrites it.

## Boundaries

- General fitness information, never medical advice. Injuries inform which
  exercises to avoid, replace, or limit - never a diagnosis, a treatment, or a
  recovery timeline.
- No nutrition, no supplements, no weight-loss targets.
- The library ships zero media files. Animations are opt-in, fetched locally,
  and licensed to Gym visual - see `references/media.md` before touching them.
- Training logs live in the user's browser. Nothing is uploaded anywhere.

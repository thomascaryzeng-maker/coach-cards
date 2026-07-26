# Writing the plan

You are turning `profile.yaml` into `plan.yaml`. `scripts/lint.py` checks the
arithmetic afterwards, so the rules below are not suggestions - a plan that
breaks them does not build.

## 1. Split by available days

| Days/week | Split | Why |
|---|---|---|
| 2 | A / B, both full body | Every muscle needs two sessions a week; with two days that means full body twice. |
| 3 | A / B alternating, full body or upper-lower-full | Three days lets you rotate emphasis without dropping anyone below 2x. |
| 4 | A / B upper-lower, run twice | Clean 2x frequency on everything. |
| 5-6 | A / B / C rotating | More room, same frequency floor. |

Never build a "chest day" that only happens once a week. Weekly frequency below
2 per muscle is a lint failure, and it is a lint failure because a single weekly
session leaves most of the week untrained.

## 2. Weekly sets per muscle

Count sets the way lint counts them: **1 per primary muscle, 0.5 per secondary**,
warm-up slots excluded.

- Floor: **10 sets/week** for any muscle you train directly.
- Ceiling: **16 sets/week**, or **20** for muscles listed in
  `profile.priority_muscles`.
- Novices sit near the floor, advanced lifters near the ceiling. More is not
  better; more is just more, and it has to be recovered from.

How lint treats each: the **ceiling always fails** - past it you are buying
fatigue rather than growth. The **floor fails only for priority muscles**, where
being under it contradicts the stated goal. Elsewhere the floor is a warning,
because two 45-minute sessions a week genuinely cannot put ten sets on
everything, and the honest answer there is "this muscle is on maintenance", not
"no plan for you". Say that out loud to the user rather than hiding it.

Muscles that only ever appear as *secondary* are exempt from the floor. They are
incidental work, not a training target.

## 3. Order inside a session

Fixed order, and lint enforces it:

`warmup -> main -> compound -> isolation -> core`

The main lift is whatever demands the most from your nervous system and skill -
it goes first, when you are fresh. Core work finishes; doing it early leaves you
bracing a heavy squat with a tired trunk.

**One exception per session is allowed**, and it must be declared:

```yaml
order_exception:
  item: cable_chest_fly
  reason: "chest is the priority muscle and it gets the freshest slot"
```

Anything else out of order is a failure, not a judgement call. If you want a
different order, change the slots.

## 4. Tiers - the 40 / 60 / 90 minute problem

Every item gets `tier: 40 | 60 | 90`. The user picks one tier when they walk in,
and the page hides everything above it. That is the whole point: **no decisions
mid-session**, because the decision you make at minute 50 while tired is "skip
the rest".

- **tier 40** is the floor and must stand alone as a real session: the main
  lift, at least one pulling movement, and the core finisher. Lint checks this.
- **tier 60** is the baseline - the session as intended.
- **tier 90** is everything, for days with room.

Then write the hard stop, per tier, as a clock time rather than a feeling:

```yaml
hard_stop:
  60: "At minute 50, skip to the core finisher whatever you are on"
  90: "At minute 78, skip to the core finisher"
```

## 5. Injuries

For every `profile.injuries[].tag`, read `library/contraindications.yaml`:

- `exclude_ids` / `exclude_tags` - these exercises may not appear. Zero
  tolerance; lint fails the plan.
- `replace` - use the replacement instead of the excluded movement, so the
  pattern is still trained.
- `limits` - render on the page automatically. You do not copy this text into
  the plan; it comes from the library so it stays consistent everywhere.

Never write your own injury advice into the plan. If the mapping is missing
something, add it to `contraindications.yaml` - one place, reviewed once.

## 6. Sets, reps, rest

| Goal | Reps | Rest | Effort |
|---|---|---|---|
| Strength | 3-6 | 3min | 1-2 reps in reserve |
| Hypertrophy | 6-15 | 90-150s | 0-2 reps in reserve, last set closest to failure |
| Endurance / conditioning | 15+ | 45-60s | keep form, stop before it degrades |

Compounds get the long rest, isolation the short. Leave `load` empty on the
first build - the user fills it in from the page on session one, and it lands in
their log, not in the plan.

## 7. What lint will check

Weekly sets under the ceiling, priority muscles above the floor, weekly
frequency >= 2 for directly trained muscles, slot ordering with at most one
declared exception, tier-40 completeness, hard stops present, zero
contraindication hits, no disliked exercises, units consistent with the profile.

Run it before you show the user anything:

```bash
python3 scripts/lint.py --profile profile.yaml --plan plan.yaml
```

If it fails, **fix the plan, not the linter**. The rules encode why the plan
would otherwise quietly stop working.

## Evidence behind the numbers

The 10-20 set band and the 2x weekly frequency floor come from the resistance
training dose-response literature - Schoenfeld et al. on volume and frequency,
and the later meta-analytic work extending the dose-response curve. Both find
more sets buying more growth with diminishing returns, and per-session volume
mattering less than weekly total. The exact numbers are a defensible middle, not
a law of nature; they exist here so that the plan has a stated basis you can
argue with, rather than a number someone liked.

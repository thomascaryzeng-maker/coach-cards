# coach-cards

A [Claude Code](https://claude.com/claude-code) skill that interviews you about
your goals, injuries, schedule and equipment, then writes you a training plan and
a single-file web page you can put on your phone's home screen.

No account, no server, no app. The page is one HTML file that works offline.

## What you get

- **A plan that knows your constraints.** Bad shoulder, three days a week, a pair
  of dumbbells and a chair - the plan is built around that, not adapted from a
  template afterwards.
- **Cards for the gym floor.** Each exercise shows the dose, the cues that mean
  you are doing it right, and the specific things that mean stop.
- **40 / 60 / 90 minute filter.** Pick your time when you walk in. The page hides
  everything above it, so there are no decisions to make while tired. The
  40-minute version is a real session, not a fragment.
- **A rest timer** that keeps counting correctly when your screen locks.
- **Weight logging** with a nudge to add load when you have completed the same
  weight twice in a row. Stored in your browser, exportable as JSON, never
  uploaded.

## What a card looks like

```
┌────────────────────────────────────────────────┐
│ 2  Barbell Bench Press                  40min  │
│                                                │
│ 4 x 6-8 · 60kg    [ Rest 180s ]                │
│ Flat-back press that builds raw pushing        │
│ strength across the whole chest.               │
│                                                │
│ ✕ Elbows flare past 90° and the bar drifts     │
│   toward your face → narrow your grip half an  │
│   inch and drop one plate                      │
│ ✕ Front-of-shoulder pinch near your chest      │
│   → stop an inch above your usual bottom       │
│     depth for the next two sessions            │
│ ⚠ Do not bottom out presses; keep the blades   │
│   set rather than shrugging to finish a rep    │
│                                                │
│ [ Watch: form demos ]                          │
│ ─────────────────────────────────────────────  │
│ 07-20 · 60kg done   07-23 · 60kg done          │
│ 📈 Two full sessions at this weight - add load │
│    next time (1-2.5kg).                        │
│ [−2.5] [−1] [ 60 ] [+1] [+2.5] □ all sets  Log │
│ ▸ How to do it / what good feels like          │
└────────────────────────────────────────────────┘
```

The warning line is not boilerplate: it is there because this user's profile
says their shoulder pinches overhead, and it renders on every pressing card
automatically.

## Install

```bash
git clone https://github.com/thomascaryzeng-maker/coach-cards.git ~/.claude/skills/coach-cards
```

Requires Python 3.9+ and PyYAML (`pip3 install pyyaml`; macOS system Python has
it already).

## Use

In Claude Code, say what you want:

> Build me a training plan. I have a home gym and about 45 minutes, four days a
> week.

It asks about your goals, training history, injuries, time and equipment - in
small batches, not a wall of questions - then generates `profile.yaml`,
`plan.yaml`, and `build/coach.html`.

Open the HTML file on your phone and add it to your home screen. If you want a
real URL for that, `bash scripts/publish.sh` puts it on GitHub Pages.

Coming back later ("this weight is too easy now", "my gym closed", "my knee is
complaining") edits the plan and rebuilds. The page updates; your log survives.

## How it holds together

```
interview  ->  profile.yaml  ->  plan.yaml  ->  build/coach.html
               who you are      what you do     what you carry
```

`plan.yaml` is the single source of truth. The HTML is generated and disposable -
never edit it, the next build overwrites it.

The interesting part is `scripts/lint.py`, which refuses to build a plan that
breaks its own rules: every muscle trained at least twice a week, weekly sets
inside a defensible range, exercises ordered warm-up first and core last with at
most one declared exception, the 40-minute tier standing on its own, and zero
exercises that your injury profile rules out. The model writes the plan; the
linter checks the arithmetic.

## Safety

The interview includes a five-question screen - chest pain, dizziness, recent
injury, night pain, clinician restrictions. Any hit stops the process and points
you at a professional. That is not a disclaimer, it is the actual behaviour: no
plan gets generated.

This is general fitness information. It is not medical advice, not a diagnosis,
and not a rehabilitation programme. Injury information is used to *avoid,
replace and limit* exercises, never to treat anything.

## Media

The repository contains no images or animations. Exercise cards link to YouTube
searches by default. Optional animated GIFs can be fetched to your own machine
with `scripts/fetch_media.py`; they belong to
[Gym visual](https://gymvisual.com/) and are not redistributable - see
[references/media.md](references/media.md).

## Contributing

The exercise library is bilingual YAML in `library/exercises/`. Read
[references/exercise-authoring.md](references/exercise-authoring.md) first - the
bar for a "red flag" (what you notice, and what you do about it) is the thing
that makes a card worth more than a list of names.

```bash
bash tests/acceptance.sh   # lint, fixtures, build, and the leak checks
```

MIT licensed. See [README.zh.md](README.zh.md) for Chinese.

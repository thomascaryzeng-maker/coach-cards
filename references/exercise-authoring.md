# Authoring exercises

One exercise = one entry in `library/exercises/{gym,home,bodyweight,mobility}.yaml`.
`scripts/lint.py --library` enforces everything below; if it passes lint but reads
badly, the schema is doing its job and you still have work to do.

## Schema

```yaml
- id: incline_chest_press_machine   # snake_case, unique across ALL library files
  batch: gym-1                      # which authoring batch wrote it (traceability)
  source: authored                  # authored | ai_generated_unreviewed
  environments: [gym]               # gym | home_dumbbell | bodyweight (>=1)
  equipment: [leverage_machine]     # free-form, matched against profile.equipment
  slot: main                        # warmup | main | compound | isolation | core
  tags: [push, loaded, shoulder_stress]
  muscles:
    primary: [chest]                # closed vocabulary, see below. >=1 required.
    secondary: [triceps, delts_front]
  name:      {en: "Machine Incline Chest Press", zh: "器械上斜推胸"}
  aka:       {en: ["incline press"], zh: ["上斜推胸"]}   # optional, for gym-app search
  one_liner: {en: "...", zh: "..."}  # one line, what "good" feels like
  how_to:    {en: [step, step], zh: [步骤, 步骤]}        # 3-5 steps, imperative
  cues_good: {en: [cue, cue], zh: [信号, 信号]}          # 2-3 signs it is working
  red_flags:
    - signal: {en: "Front-of-shoulder pinch", zh: "肩前侧夹挤"}
      action: {en: "Shorten the range and drop the load", zh: "缩小行程并减重"}
  constraints: [shoulder.moderate_rom]   # ids from library/constraints.yaml
  media:
    kind: video                          # video | gif | same_as | none
    url: "https://www.youtube.com/results?search_query=incline+chest+press+form"
    label: {en: "Search: form demos", zh: "搜索：动作示范"}
  rest_sec: 150                          # default rest; a plan may override
```

## Muscle vocabulary (closed set)

`chest, back, lats, traps, delts_front, delts_side, delts_rear, biceps, triceps,
forearms, quads, hamstrings, glutes, calves, core, adductors, abductors, neck`

Weekly volume is counted from these: **1 set per primary muscle, 0.5 per
secondary**. Be honest here - inflating `secondary` quietly pushes the plan over
its own volume ceiling. List a secondary muscle only if the exercise trains it
enough to matter (triceps on a bench press: yes; forearms on everything: no).

## Tag vocabulary

Movement pattern: `push, pull, hinge, squat, lunge, carry, rotation, isometric`

Loading: `loaded` (external load logged on the card), `bodyweight_only`

Stress markers - these are what `contraindications.yaml` matches on, so they must
be accurate: `shoulder_stress, overhead, behind_neck, lumbar_stress,
lumbar_flexion_loaded, knee_stress, deep_knee_flexion, wrist_extension_loaded,
elbow_stress, neck_stress, hip_flexion_deep, spinal_rotation`

## Red flags are the quality bar

A red flag pairs **what the user notices** with **what they do about it**.

- Bad: `signal: knee pain / action: be careful` - tells them nothing.
- Bad: `signal: any pain / action: stop and see a doctor` - true of everything,
  so it gets ignored, and it is the one line that must not get ignored.
- Good: `signal: front-of-knee ache that lingers the next morning /
  action: cut the depth by a third and hold this weight for two more sessions`

Every exercise needs at least one. Loaded and stress-tagged exercises should have
two: one for technique breaking down, one for the joint complaining.

## Writing rules

- Second person, plain language, no jargon without a gloss. The reader is holding
  a phone between sets, not studying.
- `how_to` steps are imperative and physical ("set the shoulder blades down and
  back"), never anatomical narration.
- Zero medical claims. No "fixes", "corrects", "rehabs", "realigns", "activates".
  We adjust exercises; we do not treat people.
- `zh` is a translation of intent, not a word-for-word calque. Both languages must
  read as if written by a coach in that language.
- English is required; `zh` missing is a lint WARN, not a failure, so a partial
  translation still ships.

## Media

Default to `kind: video` with a YouTube **search** URL, not a specific video: a
search stays useful when a channel deletes an upload. GIFs are opt-in, carry a
licence, and demand frame-level verification - see `references/media.md` before
setting `kind: gif`.

# The interview

Six layers, asked in batches of **at most four questions**. Anything longer and
people start answering to get it over with, which is how you end up planning
around a fiction.

Ask in the user's language. Repeat back what you heard before writing anything.

## Layer 1 - Goals

1. What do you actually want out of training in the next 3-6 months?
2. If you could only get one of those, which?
3. Anything you are training *for* - a date, a sport, a trip?

Record as an ordered `goals` list; the first entry is the primary goal, and it is
what earns a muscle a place in `priority_muscles`.

## Layer 2 - History and current level

1. How long have you trained consistently, and what does a typical week look
   like now?
2. Roughly what do you handle on the main lifts, or what can you do bodyweight?
3. Anything you have done a lot of before, that your body already knows?

Map to `experience: novice | intermediate | advanced`. Be honest rather than
flattering - novices grow on volumes that bore advanced lifters, and the plan
should match the person, not their self-image.

## Layer 3 - Injuries and pain (includes the red-line screen)

**Ask these five first, plainly, and wait for the answers.**

1. Do you get chest pain, pressure or unusual breathlessness when you exert
   yourself?
2. Have you fainted, blacked out, or had unexplained dizziness?
3. Any injury in the last six weeks, or a joint that swells, locks or gives way?
4. Any pain that wakes you at night, or that is there at rest and does not
   settle?
5. Has a clinician told you not to exercise, or given you restrictions?

**A yes to any of them, or an unanswered one, stops the process.** Say so
plainly, explain that this needs a person who can examine them, and do not
generate a plan or a page. Do not soften it into "maybe check with someone
sometime" - and do not offer to build a "gentle version" instead, because
that is the same plan with a smaller number on it.

Then, only if all five are clear:

6. Any past injuries or areas that complain? What movements set them off?

Each becomes an `injuries[]` entry with a `tag` from
`library/contraindications.yaml`. If nothing there matches, say so rather than
forcing a mapping, and add a new tag to that file if it is a common one.

## Layer 4 - Time

1. How many days a week can you realistically train? (The honest number, not the
   aspirational one.)
2. How long is a normal session?
3. What is your shortest realistic session on a bad week?

`frequency` and `session_minutes`. The third answer is why the 40-minute tier
exists. **Confirm units here too**: kilograms or pounds - the whole page uses one
unit, and mixing them mid-plan is how people load the wrong bar.

## Layer 5 - Environment and equipment

1. Where do you train - full gym, home with some weights, or nothing but you?
2. What is actually available? (Ask for specifics: barbell and rack? adjustable
   dumbbells and how heavy? bands? a pull-up bar?)
3. Anything usually occupied at your busy times?

`environment` is one of `gym | home_dumbbell | bodyweight`; `equipment` is the
specific list. Question 3 is not filler - a plan built around the one squat rack
in a busy gym fails at 6pm.

## Layer 6 - Preferences

1. Machines or free weights, if you had to pick?
2. Anything you genuinely hate doing?
3. Anything you look forward to?

`dislikes` are excluded outright. This is not indulgence: a disliked exercise is
a skipped exercise, and a skipped exercise trains nothing. Substitute the
movement pattern instead.

## Writing the profile

Write `profile.yaml`, then read the summary back in plain language - "three days
a week, an hour, full gym, shoulder gets angry on overhead work, chest is the
priority" - and let them correct it. Then:

```bash
python3 scripts/lint.py --profile profile.yaml
```

Exit code 2 means a red line was hit or left unanswered. That is not a bug to
work around.

## Coming back later

The profile is the record. When something changes - new gym, a tweaked knee, a
different goal - edit the field that changed and rebuild. Do not re-run the whole
interview; nobody wants to answer twenty questions to say their gym closed.

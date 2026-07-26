# Media: video links by default, GIFs by choice

## Default: a search link, not a file

Every exercise ships with `kind: video` and a YouTube **search** URL. Not a
specific video id - channels delete uploads, and a dead embed on a card is worse
than no card at all. A search query stays useful for years.

This means the repository contains **zero media files**, which is checked:

```bash
find . -name '*.gif' -o -name '*.png' -o -name '*.jpg'   # must be empty
```

## Optional: animated GIFs on your own machine

If you want animations on the cards, `scripts/fetch_media.py` downloads them
from the [exercises-dataset](https://github.com/hasaneyldrm/exercises-dataset)
project into `media/gif/`, which is gitignored. `build.py` embeds only the files
it finds there; without them the cards fall back to video links.

### The licence, plainly

The dataset's exercise **data** is MIT. The **media is not**. The animations are
the property of **Gym visual** (gymvisual.com), redistributed in that dataset
with the rights holder's specific permission, at 180x180, with attribution
required.

What follows from that:

- **Cloning a repo is not a licence.** If you use these animations in anything
  you distribute, read Gym visual's terms and get your own permission.
- Keep the attribution. When GIFs are embedded, the generated page renders
  "Animations © Gym visual - gymvisual.com" in the footer automatically. Do not
  strip it.
- Never commit the files here, or to any public repo of your own.

## Verifying a GIF before you trust it

Matching an animation to an exercise by reading its text description does not
work. It looks like it works, which is the problem: the name matches, the
muscle group matches, and the animation shows a different movement.

So the linter will not accept a GIF entry without evidence you looked at the
frames:

```yaml
media:
  kind: gif
  dataset_id: "1299"
  match: equivalent          # exact | equivalent
  match_note: "dataset shows a generic incline machine; same path, different pad angle"
  verification:
    method: "frames"         # you actually watched it
    checked_on: 2026-07-26
    cues:                    # >= 2 things you SAW, not things you read
      - "seated, back flat on the pad, handles start at lower-chest height"
      - "pressing path goes up and forward, elbows stay under the wrists"
```

Pull the first, middle and last frame and look at them. Two specific cues, in
your own words, describing what the body is doing. If you cannot write two, you
did not check it - and `match: equivalent` without a `match_note` explaining the
difference is rejected outright.

Anything that turns out to be the wrong movement: fix the mapping or drop to
`kind: video`. Keep a note of what was wrong and why, so nobody re-adds it in six
months.

# Browser checks

`tests/acceptance.sh` proves the page builds and is self-contained. It cannot
prove the page *works* - that needs a browser. These are the four things worth
checking by hand after any change to `templates/shell.html` or `scripts/build.py`.

Serve the build directory (the file:// protocol restricts localStorage in some
browsers, and it is not how the page is actually used):

```bash
python3 scripts/build.py --profile fixtures/profile-shoulder-gym.yaml \
    --plan fixtures/plan-shoulder-gym.yaml --out build/coach-shoulder-gym.html
cd build && python3 -m http.server 8777
# open http://localhost:8777/coach-shoulder-gym.html
```

## 1. Duration filter

Tap 40 / 60 / 90 on day A. Expected card counts with the shipped fixture: **4 /
5 / 7**. At 40 the visible cards are the warm-up, the bench press, the pulldown
and the plank - a session that stands on its own, not a fragment.

Reload. The tier you last chose is still selected, per session.

## 2. Weight log

On a loaded card: the step buttons move the weight field (+2.5, +2.5, +1 from
empty gives 6). Tick "all sets completed", tap "Log it".

Reload the page. The entry is still there and the weight field is pre-filled
with it. Log again the same day - the entry is **overwritten**, not appended.

## 3. Progression prompt

Seed two completed sessions at the same weight:

```js
localStorage.setItem('coach.log.barbell_bench_press', JSON.stringify([
  {d:'2026-07-20', w:60, full:true}, {d:'2026-07-23', w:60, full:true}]));
location.reload();
```

The green "add load next time" band appears, with increments matching the
plan's unit. Set the second entry's `full` to `false` and reload - the band must
**not** appear. Two sessions you did not complete are not evidence of anything.

## 4. Rest timer

Tap a rest button. The bar shows the full duration and counts down.

The important property is that it survives a locked screen. To check without
locking anything, freeze the clock forward and let the repaint run:

```js
document.querySelector('.timer').click();
const real = Date.now; Date.now = () => real() + 100000;
await new Promise(r => setTimeout(r, 400));
document.querySelector('#clock .t').textContent;   // ~1:20 on a 180s rest
Date.now = real;
```

If that reads 2:59, the timer has regressed to counting ticks and will short
your rest every time the phone sleeps.

## Also worth a look

- **Dark mode**: toggle it, reload, it sticks.
- **Chinese build**: `build/coach-home-dumbbell.html` - all UI furniture in
  Chinese, no English leaking through.
- **No-injury profile**: that same page must show **no limits banner at all**,
  rather than an empty box or somebody else's rules.

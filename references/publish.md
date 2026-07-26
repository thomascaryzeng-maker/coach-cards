# Publishing to a phone home screen

The page works as a local file. Publishing is optional, and only worth doing for
one reason: a URL can become a home-screen icon, and a `file://` path cannot.

## With the GitHub CLI

```bash
bash scripts/publish.sh
```

First run creates a public repo with a random suffix - `coach-cards-a1b2c3d4` -
pushes the page as `index.html`, enables Pages, and records the repo name in
`.coach-publish`. Every later run reads that file and pushes to the same repo.

**The URL must never change.** Once someone adds the page to their home screen,
that icon points at that exact URL forever. Publish somewhere new and the icon
keeps opening the old version - silently, with no error, possibly for months.
This is why `publish.sh` refuses to pick a new name once `.coach-publish` exists,
and why "just make a new repo, it's cleaner" is the one shortcut not to take.

The repo is public: anyone with the URL can read it. It contains your training
plan and nothing else - no logs, which never leave the browser - but decide
knowingly. For a private page, use any static host with access control and skip
`publish.sh`.

## Without the GitHub CLI

`build/coach.html` is a complete page. Put it anywhere that serves static files -
Netlify drop, Cloudflare Pages, an S3 bucket, a Raspberry Pi. There is no build
step and no server requirement.

Or skip hosting: AirDrop or email the file to yourself and open it locally. You
lose the home-screen icon and keep everything else, including the log.

## Adding it to a home screen

- **iOS Safari**: Share -> Add to Home Screen
- **Android Chrome**: menu -> Add to Home screen

It then opens full screen, without browser chrome, and looks like an app.

## Updating

Change `plan.yaml`, rebuild, publish again:

```bash
python3 scripts/build.py --profile profile.yaml --plan plan.yaml
bash scripts/publish.sh
```

Same URL, same icon, new content. The weight log survives, because it lives in
the browser's storage keyed to the origin - which is the second reason the URL
must not change.

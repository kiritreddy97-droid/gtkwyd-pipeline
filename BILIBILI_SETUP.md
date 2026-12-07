# Bilibili cross-posting

Every video uploaded to YouTube (main channel videos + Shorts, Telugu videos/Shorts/drama,
and the daily explainers) is also uploaded to Bilibili right after, with the same title,
description, tags and thumbnail plus a link back to the YouTube video.

Bilibili has no public upload API for individual creators, so this uses the open-source
[`biliup`](https://github.com/biliup/biliup) CLI. A Bilibili failure never undoes or blocks a
YouTube upload; it is logged and recorded as `bilibili_last_error` in the history entry.
Until you do the setup below it is a logged no-op.

## One-time setup (your own machine)

1. `pip install biliup`
2. `biliup login` - scan the QR code with the Bilibili app. This writes a `cookies.json`.
3. Save it as `bilibili_cookies.json` in the project root (git-ignored) for local runs.
4. For GitHub Actions: repo Settings -> Secrets -> add **`BILI_COOKIES`** with the file's full contents.
   The publish / telugu / explainer workflows install `biliup` and write the file when the secret exists.

## Config (`[bilibili]` in config.toml)

| key | meaning |
|---|---|
| `enabled` | turn cross-posting off without removing credentials |
| `tid` | Bilibili partition id (201 science, 228 history, 208 study) |
| `original` | `true` = original work, `false` = repost (adds the YouTube source link) |

## Caveats

- Cookies expire (typically weeks to months); when posts start failing with a login error,
  re-run `biliup login` and update the `BILI_COOKIES` secret.
- Bilibili may apply risk control to overseas datacenter IPs (GitHub runners). If uploads fail
  from CI but work locally, run the upload from a machine/IP Bilibili trusts.
- New accounts have upload limits and every video goes through Bilibili review.
- Content is posted as-is (English / Telugu audio); Bilibili has no auto-translation.
- The `biliup upload` flags used (`--copyright --tid --title --desc --tag --cover --source`)
  could not be exercised against the real service from this build environment; do one manual
  run (`python explainer_daily.py --lang en`) and check the log for `[bilibili] posted`.

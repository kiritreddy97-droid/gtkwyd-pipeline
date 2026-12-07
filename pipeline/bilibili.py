"""Bilibili cross-posting: every video that goes to YouTube is also sent to Bilibili.

Bilibili has no public upload API for individual creators, so this wraps the
open-source `biliup` command-line uploader (pip install biliup). Auth mirrors
the other platforms here: you log in ONCE on your own machine with
`biliup login` (QR code scan in the Bilibili app) which writes a cookies file,
and this code is only handed that file. No password is ever seen by this code.

Files / env (see BILIBILI_SETUP.md):
  bilibili_cookies.json   - written by `biliup login`; git-ignored. In CI it is
                            rebuilt from the BILI_COOKIES GitHub Secret.

Design rule (same as instagram.py): a Bilibili failure must NEVER undo or block
a YouTube upload. cross_post() never raises; it returns fields to merge into the
history entry. Unconfigured (no cookies file) is a logged no-op, not an error.
"""
from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

from .util import ROOT

COOKIES = ROOT / "bilibili_cookies.json"
DEFAULT_TID = 201          # 知识 > 科学科普 (science & popularisation)
TITLE_MAX = 80             # Bilibili hard limits
DESC_MAX = 2000
TAG_MAX = 10
TAG_LEN = 20
UPLOAD_TIMEOUT = 40 * 60   # seconds


def is_configured() -> bool:
    return COOKIES.exists() and shutil.which("biliup") is not None


def _clean_tags(tags: list[str]) -> list[str]:
    out: list[str] = []
    for t in tags:
        t = re.sub(r"[#,\s]+", "", str(t))[:TAG_LEN]
        if t and t not in out:
            out.append(t)
        if len(out) >= TAG_MAX:
            break
    return out


def upload(video: Path, *, title: str, description: str, tags: list[str],
           youtube_id: str | None = None, thumbnail: Path | None = None,
           tid: int = DEFAULT_TID, original: bool = True) -> None:
    """Upload one video via the biliup CLI. Raises RuntimeError on failure."""
    desc = description
    if youtube_id:
        desc = f"{description}\n\nYouTube: https://youtu.be/{youtube_id}"
    cmd = ["biliup", "-u", str(COOKIES), "upload",
           "--copyright", "1" if original else "2",
           "--tid", str(tid),
           "--title", title[:TITLE_MAX],
           "--desc", desc[:DESC_MAX],
           "--tag", ",".join(_clean_tags(tags) or ["education"])]
    if not original and youtube_id:
        cmd += ["--source", f"https://youtu.be/{youtube_id}"]
    if thumbnail and Path(thumbnail).exists():
        cmd += ["--cover", str(thumbnail)]
    cmd.append(str(video))

    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=UPLOAD_TIMEOUT)
    if proc.returncode != 0:
        raise RuntimeError(f"biliup exited {proc.returncode}: "
                           f"{(proc.stderr or proc.stdout).strip()[-500:]}")


def cross_post(video: Path, *, title: str, description: str, tags: list[str],
               youtube_id: str | None, cfg: dict, thumbnail: Path | None = None,
               tid: int | None = None) -> dict:
    """Never raises. Returns {"bilibili_posted": True} or {"bilibili_last_error": ...}
    (or {} when disabled/unconfigured) to merge into the history.jsonl entry."""
    bcfg = cfg.get("bilibili", {})
    if not bcfg.get("enabled", True):
        return {}
    if not is_configured():
        print("[bilibili] not configured (no bilibili_cookies.json / biliup) - skipping")
        return {}
    try:
        upload(video, title=title, description=description, tags=tags,
               youtube_id=youtube_id, thumbnail=thumbnail,
               tid=int(tid or bcfg.get("tid", DEFAULT_TID)),
               original=bool(bcfg.get("original", True)))
    except Exception as e:  # noqa: BLE001 - never undo a good YouTube upload
        print(f"[bilibili] FAILED to post {title!r}: {e}")
        return {"bilibili_last_error": str(e)[:500]}
    print(f"[bilibili] posted {title!r}")
    return {"bilibili_posted": True}

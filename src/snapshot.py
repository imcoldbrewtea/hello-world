#!/usr/bin/env python3
"""Daily snapshot collector: fetches a source, appends one dated record.

Append-only by design. The asset here is *history*, not a single result --
a first run produces one row and proves nothing about compounding.
Idempotent per date: re-running the same day replaces that row instead of
duplicating it, so cron retries are safe.
"""
from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path

HN_ALGOLIA = "https://hn.algolia.com/api/v1/search"
UA = "snapshot-collector/1.0 (+agent-zero)"


def _get(url: str, timeout: int = 20) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def collect_hn_frontpage(limit: int = 30) -> dict:
    """Snapshot the current Hacker News front page."""
    data = _get(f"{HN_ALGOLIA}?tags=front_page&hitsPerPage={limit}")
    hits = data.get("hits", [])
    return {
        "source": "hn_front_page",
        "item_count": len(hits),
        "items": [
            {
                "id": h.get("objectID"),
                "title": h.get("title"),
                "points": h.get("points"),
                "comments": h.get("num_comments"),
            }
            for h in hits
        ],
    }


COLLECTORS = {"hn": collect_hn_frontpage}


def _row_path(out: Path) -> Path:
    return out / f"history-{date.today().year}.jsonl"


def append_record(out: Path, record: dict) -> tuple[bool, int]:
    """Append a dated record, replacing any existing record for that date.

    Keyed on `date`, not `collected_at`: cron retries and manual re-runs on
    the same day must overwrite, not accumulate. Measured before the fix --
    four spaced runs produced four rows for one date.

    Returns (replaced_existing, total_lines).
    """
    path = _row_path(out)
    lines: list[str] = []
    if path.exists():
        lines = [l for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
    payload = json.dumps(record, ensure_ascii=False, sort_keys=True)
    replaced = False
    kept: list[str] = []
    for line in lines:
        try:
            prev = json.loads(line)
        except json.JSONDecodeError:
            kept.append(line)
            continue
        if prev.get("date") == record["date"]:
            # keep the first occurrence, drop any later duplicates
            if not replaced:
                kept.append(payload)
                replaced = True
        else:
            kept.append(line)
    if not replaced:
        kept.append(payload)
    path.write_text("\n".join(kept) + "\n", encoding="utf-8")
    return replaced, len(kept)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Append one dated snapshot record.")
    ap.add_argument("source", nargs="?", default="hn", choices=sorted(COLLECTORS))
    ap.add_argument("--out", default="data", help="directory for JSONL history")
    args = ap.parse_args(argv)

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    try:
        body = COLLECTORS[args.source]()
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        print(f"collect {args.source} failed: {exc}", file=sys.stderr)
        return 1

    record = {
        "collected_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "date": date.today().isoformat(),
        **body,
    }
    replaced, total = append_record(out, record)
    verb = "replaced" if replaced else "appended"
    print(f"{verb} {record['date']} -> {record.get('item_count', 0)} items (history now {total} rows)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

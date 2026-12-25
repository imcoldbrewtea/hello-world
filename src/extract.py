#!/usr/bin/env python3
"""OCR a receipt/invoice image into structured JSON.

Pipeline: tesseract TSV word boxes -> line clustering -> field extraction.
Typed fields instead of raw text, because callers want values, not blobs.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

MONEY_TAIL = re.compile(r"(?<![\w.])(\$?\s?[\d][\d.,]*\d)\s*$")
TOTAL = re.compile(r"\b(?:total|amount\s*due|balance\s*due|grand\s*total)\b", re.I)
INVOICE = re.compile(r"\b(?:invoice|receipt|order)\s*(?:no\.?|number|#)\s*[:#]?\s*([A-Za-z0-9][A-Za-z0-9_-]{2,})\b", re.I)
DATE = re.compile(r"\b(\d{4}-\d{2}-\d{2}|\d{1,2}[/-]\d{1,2}[/-]\d{2,4})\b")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
LINE_ITEM = re.compile(r"^\s*(\d+)\s+(.+?)\s+(\$\s?\d[\d.,]*)\s*$")


def _ocr_tsv(image: Path) -> list[dict]:
    """Return word-level OCR results with bounding boxes."""
    if shutil.which("tesseract") is None:
        raise RuntimeError("tesseract not installed")
    out = subprocess.run(
        ["tesseract", str(image), "stdout", "--psm", "6", "tsv"],
        capture_output=True, text=True, check=True,
    ).stdout
    words = []
    for line in out.splitlines()[1:]:
        parts = line.split("\t")
        if len(parts) < 12 or parts[11].strip() == "-1":
            continue
        text = parts[11].strip()
        if text:
            words.append({
                "text": text,
                "conf": float(parts[10]),
                "x": int(parts[6]),
                "y": int(parts[7]),
                "h": int(parts[8]),
            })
    return words


def _cluster_lines(words: list[dict]) -> list[str]:
    """Group word boxes into reading-order lines."""
    if not words:
        return []
    words.sort(key=lambda w: (w["y"], w["x"]))
    rows: dict[int, list[dict]] = defaultdict(list)
    for w in words:
        placed = False
        for key in sorted(rows, reverse=True):
            if abs(w["y"] - key) <= max(6, w["h"] // 2):
                rows[key].append(w)
                placed = True
                break
        if not placed:
            rows[w["y"]].append(w)
    lines = []
    for key in sorted(rows):
        parts = sorted(rows[key], key=lambda w: w["x"])
        lines.append(" ".join(p["text"] for p in parts))
    return lines


def _money(raw: str) -> float | None:
    """Normalise a money string into a float.

    Separators are ambiguous across locales, so the one whose tail holds 1-2
    digits is treated as the decimal mark; a lone 3-digit group is thousands.
    """
    cleaned = re.sub(r"[^0-9.,]", "", raw)
    if not cleaned:
        return None
    if re.fullmatch(r"[\d.,]*", cleaned) is None:
        return None
    seps = [i for i, ch in enumerate(cleaned) if ch in ".,"]
    if not seps:
        return float(cleaned)
    decimal_at = None
    for i in reversed(seps):
        if len(cleaned) - i - 1 in (1, 2):
            decimal_at = i
            break
    if decimal_at is None:
        return float(re.sub(r"[,.]", "", cleaned))
    # strip separators on each side independently so fraction digits
    # cannot leak into the integer part
    whole = re.sub(r"[,.]", "", cleaned[:decimal_at])
    frac = re.sub(r"[,.]", "", cleaned[decimal_at + 1:])
    if not whole:
        whole = "0"
    return float(f"{whole}.{frac}" if frac else whole)


def extract(image: str | Path) -> dict:
    """Run OCR and pull structured fields out of an image."""
    path = Path(image)
    words = _ocr_tsv(path)
    lines = _cluster_lines(words)

    result: dict = {
        "source": path.name,
        "lines": lines,
        "invoice_number": None,
        "date": None,
        "email": None,
        "total": None,
        "currency": None,
        "line_items": [],
        "low_confidence": False,
        "word_count": len(words),
    }

    for line in lines:
        m = INVOICE.search(line)
        if m and result["invoice_number"] is None:
            result["invoice_number"] = m.group(1)
        m = DATE.search(line)
        if m and result["date"] is None:
            result["date"] = m.group(1)
        m = EMAIL.search(line)
        if m and result["email"] is None:
            result["email"] = m.group(0)
        m = MONEY_TAIL.search(line)
        if TOTAL.search(line) and m:
            result["total"] = _money(m.group(1))
            result["currency"] = "USD" if "$" in line else "OTHER"
        li = LINE_ITEM.match(line)
        if li and not TOTAL.search(line):
            result["line_items"].append({
                "qty": int(li.group(1)),
                "description": li.group(2).strip(),
                "amount": _money(li.group(3)),
            })

    if words:
        result["low_confidence"] = (sum(w["conf"] for w in words) / len(words)) < 70
    return result


if __name__ == "__main__":
    for arg in sys.argv[1:]:
        print(json.dumps(extract(arg), indent=2, ensure_ascii=False))

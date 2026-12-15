"""Core template-filling logic for docfill."""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path
from typing import Any, Mapping

PLACEHOLDER = re.compile(r"\{\{\s*([A-Za-z_][A-Za-z0-9_]*)\s*\}\}")


class DocfillError(Exception):
    """Raised for user-facing errors (bad input, missing fields)."""


def find_placeholders(template: str) -> list[str]:
    """Return placeholder names in order of first appearance, de-duplicated."""
    seen: list[str] = []
    for name in PLACEHOLDER.findall(template):
        if name not in seen:
            seen.append(name)
    return seen


def check_fields(template: str, data: Mapping[str, Any]) -> tuple[list[str], list[str]]:
    """Return (missing, extra): fields the template needs but data lacks,
    and fields data provides that the template never uses."""
    needed = find_placeholders(template)
    missing = [name for name in needed if name not in data]
    extra = [name for name in data if name not in needed]
    return missing, extra


def fill(template: str, data: Mapping[str, Any]) -> str:
    """Replace every {{placeholder}} in *template* with values from *data*.

    Raises DocfillError listing every missing field, so a document is
    never silently produced with blanks.
    """
    missing, _ = check_fields(template, data)
    if missing:
        raise DocfillError("missing value(s) for: " + ", ".join(missing))
    return PLACEHOLDER.sub(lambda m: str(data[m.group(1)]), template)


def load_json_data(path: Path) -> dict[str, Any]:
    """Load a flat JSON object of field values."""
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise DocfillError(f"{path}: invalid JSON ({exc})") from exc
    if not isinstance(raw, dict):
        raise DocfillError(f"{path}: expected a JSON object of field values")
    return raw


def load_csv_rows(path: Path) -> list[dict[str, str]]:
    """Load CSV rows as dicts; the header row names the fields."""
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames:
            raise DocfillError(f"{path}: CSV file has no header row")
        rows = [dict(row) for row in reader]
    if not rows:
        raise DocfillError(f"{path}: CSV file has no data rows")
    return rows


def safe_filename(value: str) -> str:
    """Turn an arbitrary value into a filesystem-safe file name stem."""
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "-", value.strip()).strip("-.")
    return cleaned or "document"

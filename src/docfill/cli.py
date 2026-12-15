"""Command-line interface for docfill."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .core import (
    DocfillError,
    check_fields,
    fill,
    find_placeholders,
    load_csv_rows,
    load_json_data,
    safe_filename,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="docfill",
        description="Fill {{placeholder}} templates from JSON or CSV data.",
    )
    parser.add_argument("template", type=Path, help="template file (text or Markdown)")
    parser.add_argument(
        "data", type=Path, help="data file: .json object, or .csv with a header row"
    )
    parser.add_argument("-o", "--output", type=Path, help="write result here (default: stdout)")
    parser.add_argument(
        "--batch",
        action="store_true",
        help="CSV only: produce one output file per row",
    )
    parser.add_argument(
        "--out-dir", type=Path, default=Path("out"), help="batch output directory (default: out/)"
    )
    parser.add_argument(
        "--name-field",
        help="batch: CSV column used to name each output file (default: row number)",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="only report missing/extra fields; do not write output",
    )
    return parser


def _read_template(path: Path) -> str:
    if not path.is_file():
        raise DocfillError(f"template not found: {path}")
    return path.read_text(encoding="utf-8")


def _check(template: str, records: list[dict]) -> int:
    needed = find_placeholders(template)
    print(f"template fields ({len(needed)}): {', '.join(needed) or '(none)'}")
    ok = True
    for index, record in enumerate(records, start=1):
        missing, extra = check_fields(template, record)
        label = f"record {index}" if len(records) > 1 else "data"
        if missing:
            ok = False
            print(f"{label}: MISSING {', '.join(missing)}")
        if extra:
            print(f"{label}: extra (unused) {', '.join(extra)}")
        if not missing and not extra:
            print(f"{label}: ok")
    return 0 if ok else 1


def _run_batch(template: str, rows: list[dict], args: argparse.Namespace) -> int:
    args.out_dir.mkdir(parents=True, exist_ok=True)
    suffix = args.template.suffix or ".txt"
    for index, row in enumerate(rows, start=1):
        try:
            rendered = fill(template, row)
        except DocfillError as exc:
            raise DocfillError(f"row {index}: {exc}") from exc
        if args.name_field:
            if args.name_field not in row:
                raise DocfillError(f"--name-field {args.name_field!r} is not a CSV column")
            stem = safe_filename(row[args.name_field])
        else:
            stem = f"{args.template.stem}-{index:03d}"
        target = args.out_dir / f"{stem}{suffix}"
        target.write_text(rendered, encoding="utf-8")
        print(f"wrote {target}")
    return 0


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        template = _read_template(args.template)
        if not args.data.is_file():
            raise DocfillError(f"data file not found: {args.data}")
        suffix = args.data.suffix.lower()
        if suffix == ".csv":
            records: list[dict] = load_csv_rows(args.data)  # type: ignore[assignment]
        elif suffix == ".json":
            if args.batch:
                raise DocfillError("--batch needs a CSV data file, not JSON")
            records = [load_json_data(args.data)]
        else:
            raise DocfillError(f"unsupported data file type {suffix!r}; use .json or .csv")

        if args.check:
            return _check(template, records)
        if args.batch:
            return _run_batch(template, records, args)
        if len(records) > 1:
            raise DocfillError(
                f"CSV has {len(records)} rows; use --batch for one output per row"
            )
        rendered = fill(template, records[0])
        if args.output:
            args.output.write_text(rendered, encoding="utf-8")
            print(f"wrote {args.output}")
        else:
            sys.stdout.write(rendered)
            if not rendered.endswith("\n"):
                sys.stdout.write("\n")
        return 0
    except DocfillError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

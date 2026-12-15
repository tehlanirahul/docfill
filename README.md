# docfill

Fill `{{placeholder}}` document templates from JSON or CSV data — one
document, or a whole batch from a spreadsheet. No dependencies, Python
standard library only.

## Why

Offer letters, invoices, certificates, form letters: the same document with
a handful of fields changed. Copy-pasting and find-and-replacing is slow and
error-prone — one missed placeholder and a letter goes out addressed to
`{{candidate_name}}`. docfill treats the template and the data as separate
things, refuses to produce a document with missing values, and can generate
one file per row of a CSV in a single command.

## Install

```bash
git clone https://github.com/tehlanirahul/docfill.git
cd docfill
pip install .
```

Or run it without installing, from the repo root:

```bash
PYTHONPATH=src python -m docfill --help
```

Requires Python 3.10 or newer.

## Usage

A template is any text or Markdown file with `{{field}}` placeholders:

```markdown
Dear {{candidate_name}},

We are pleased to offer you the position of {{role}} at {{company}},
starting on {{start_date}}.
```

### Single document from JSON

```bash
docfill examples/offer-letter.md examples/offer.json
```

```text
# Offer of Employment

Dear Priya Sharma,

We are pleased to offer you the position of Cloud Solutions Architect at Northwind Consulting,
starting on 2026-02-02. Your annual salary will be $145,000,
paid bi-weekly.
...
```

Add `-o filled.md` to write to a file instead of stdout.

### Batch mode from CSV

One output file per CSV row; the header row names the fields:

```bash
docfill examples/offer-letter.md examples/candidates.csv \
    --batch --out-dir out --name-field candidate_name
```

```text
wrote out/Priya-Sharma.md
wrote out/Daniel-Osei.md
wrote out/Mei-Ling-Chen.md
```

Without `--name-field`, files are numbered (`offer-letter-001.md`, ...).

### Check before you generate

`--check` reports missing and unused fields without writing anything —
useful when a spreadsheet changes shape:

```bash
docfill examples/offer-letter.md examples/candidates.csv --check
```

```text
template fields (8): candidate_name, role, company, start_date, salary, pay_schedule, reply_by, hiring_manager
record 1: ok
record 2: ok
record 3: ok
```

Exit code is 1 if any record is missing a field, 2 for usage/input errors,
0 on success — so it drops cleanly into scripts and CI.

## Features

- `{{placeholder}}` syntax with optional inner whitespace (`{{ name }}`)
- JSON object or CSV (header row = field names) as the data source
- Batch mode: one document per CSV row, named by any column
- `--check` mode listing missing/extra fields per record
- Fails loudly, naming every missing field, instead of emitting blanks
- Zero dependencies; works anywhere Python 3.10+ runs

## Development

```bash
python -m unittest discover -s tests -v
```

## License

MIT — see [LICENSE](LICENSE).

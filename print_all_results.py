"""Dump every saved result in results/ (plus RESULTS.md) into ONE text file.

Run from the engineiq project root (the folder that contains results/ and tasks.py):
    python print_all_results.py
Output: ALL_RESULTS_PRINTOUT.txt  (upload this file to Claude)
"""
import json
import pathlib
import sys

import pandas as pd

ROOT = pathlib.Path("results")
if not ROOT.exists():
    sys.exit("No results/ folder here. cd into the engineiq project folder first.")

# folders that are only backups: skip them so numbers are not duplicated
SKIP = {"phase10_v3_backup", "results_baseline_v1"}

pd.set_option("display.max_columns", None)
pd.set_option("display.width", 250)
pd.set_option("display.max_rows", None)

OUT = pathlib.Path("ALL_RESULTS_PRINTOUT.txt")
f = OUT.open("w", encoding="utf-8", errors="replace")


def emit(text=""):
    f.write(text + "\n")


def header(title):
    emit("=" * 100)
    emit(title)
    emit("=" * 100)


def skipped(p):
    return any(part in SKIP for part in p.parts)


def read_any(p):
    """Read text; try utf-8, then Windows cp1252, then replace bad bytes."""
    raw = p.read_bytes()
    for enc in ("utf-8", "cp1252"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            pass
    return raw.decode("utf-8", errors="replace")


top = pathlib.Path("RESULTS.md")
if top.exists():
    header("RESULTS.md")
    emit(read_any(top))

n_csv = n_other = 0

for p in sorted(ROOT.rglob("*.csv")):
    if skipped(p):
        continue
    header(str(p))
    try:
        try:
            df = pd.read_csv(p)
        except UnicodeDecodeError:
            df = pd.read_csv(p, encoding="cp1252")
        emit(f"rows={len(df)} cols={len(df.columns)}")
        emit(df.to_string(index=False))
        n_csv += 1
    except Exception as e:  # noqa: BLE001
        emit(f"COULD NOT READ: {e}")
    emit()

for p in sorted(list(ROOT.rglob("*.md")) + list(ROOT.rglob("*.json")) + list(ROOT.rglob("*.jsonl"))):
    if skipped(p):
        continue
    header(str(p))
    try:
        text = read_any(p)
        if p.suffix == ".json":
            text = json.dumps(json.loads(text), indent=2, ensure_ascii=False)
        emit(text[:200_000])
        n_other += 1
    except Exception as e:  # noqa: BLE001
        emit(f"COULD NOT READ: {e}")
    emit()

header("FILE LISTING of results/ (images, models, everything)")
for p in sorted(ROOT.rglob("*")):
    if p.is_file() and not skipped(p):
        emit(f"{p}  ({p.stat().st_size} bytes)")

f.close()
print(f"Done. {n_csv} CSV files and {n_other} md/json files written to {OUT.resolve()}")
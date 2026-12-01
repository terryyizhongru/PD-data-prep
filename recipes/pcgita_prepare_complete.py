#!/usr/bin/env python3
"""
PC-GITA preparation for the complete metadata table.
"""
import csv
from pathlib import Path

META = Path("data/standardised/PCGITA/metadata")
FULL = Path("data/processed/PCGITA/metadata/pcgita_full.csv")
OUT = Path("data/processed/PCGITA/metadata/pcgita_complete.csv")
SOURCE = "PCGITA_metadata.csv"
ID_COLUMN = "RECODING ORIGINAL NAME"
PREFIX = "PCGITA_"
NULL = "null"
SKIP = {ID_COLUMN}

def clean(value):
    return (value or "").strip() or NULL

def read(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        return reader.fieldnames, list(reader)

def prepare_pcgita():
    src_cols, source = read(META / SOURCE)
    full_cols, rows = read(FULL)
    by_speaker = {r[ID_COLUMN].strip(): r for r in source}
    src_cols = [c for c in src_cols if c not in SKIP]

    for row in rows:
        src = by_speaker[row["Speaker_id"].removeprefix(PREFIX)]
        row.update({c: clean(src[c]) for c in src_cols})

    with open(OUT, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=full_cols + src_cols, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} rows, {len(full_cols + src_cols)} columns -> {OUT}")

if __name__ == "__main__":
    prepare_pcgita()

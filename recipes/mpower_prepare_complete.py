#!/usr/bin/env python3
"""
mPower preparation for the complete metadata table.
"""
import csv
from pathlib import Path

META = Path("data/standardised/MPOWER/metadata")
FULL = Path("data/processed/MPOWER/metadata/mpower_full.csv")
OUT = Path("data/processed/MPOWER/metadata/mpower_complete.csv")
SOURCE = "audio_with_demo_updrs_complete.csv"
NULL = "null"
SKIP = {
    "participantID", "demo_professional-diagnosis", "audio_filename", "audio_local_path",
    "audio_audio.m4a",
}

def clean(value):
    return (value or "").strip() or NULL

def read(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        return reader.fieldnames, list(reader)

def prepare_mpower():
    src_cols, source = read(META / SOURCE)
    full_cols, rows = read(FULL)
    by_file = {r["audio_filename"].strip(): r for r in source}
    src_cols = [c for c in src_cols if c not in SKIP]

    for row in rows:
        src = by_file[Path(row["Path"]).name]
        row.update({c: clean(src[c]) for c in src_cols})

    with open(OUT, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=full_cols + src_cols, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} rows, {len(full_cols + src_cols)} columns -> {OUT}")

if __name__ == "__main__":
    prepare_mpower()

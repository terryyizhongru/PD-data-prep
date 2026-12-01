#!/usr/bin/env python3
"""
EWA-DB preparation for the complete metadata table.
"""
import csv
from pathlib import Path

META = Path("data/standardised/EWADB/metadata")
FULL = Path("data/processed/EWADB/metadata/ewadb_full.csv")
OUT = Path("data/processed/EWADB/metadata/ewadb_complete.csv")
PREFIX = "EWADB_"
NULL = "null"
NOT_AVAILABLE = {"", "<not-available>", "X"}
MISSING_AGE = "2022"
SKIP = {"SPEAKER_CODE", "DIAGNOSIS", "AUDIOFILE"}

def clean(value):
    value = (value or "").strip()
    return NULL if value in NOT_AVAILABLE else value

def read(path, delimiter):
    with open(path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, delimiter=delimiter)
        return reader.fieldnames, list(reader)

def flat_name(audio):
    """AUDIOFILE path -> <speaker>_<folder>_<item>"""
    _, speaker, folder, item = [p for p in audio.split("/") if p not in ("", ".")]
    return f"{speaker}_{folder}_{item}"

def prepare_ewadb():
    sp_cols, speakers = read(META / "SPEAKERS.TSV", "\t")
    f_cols, files = read(META / "FILES.TSV", "\t")
    full_cols, rows = read(FULL, ",")
    by_speaker = {r["SPEAKER_CODE"].strip(): r for r in speakers}
    by_file = {flat_name(r["AUDIOFILE"].strip()): r for r in files if clean(r["AUDIOFILE"]) != NULL}
    f_extra = [c for c in f_cols if c not in sp_cols and c not in SKIP]
    sp_cols = [c for c in sp_cols if c not in SKIP]

    for row in rows:
        sp = by_speaker[row["Speaker_id"].removeprefix(PREFIX)]
        fl = by_file[Path(row["Path"]).name]
        row.update({c: clean(sp[c]) for c in sp_cols})
        row.update({c: clean(fl[c]) for c in f_extra})
        if row["AGE"] == MISSING_AGE:
            row["AGE"] = NULL

    with open(OUT, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=full_cols + sp_cols + f_extra, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} rows, {len(full_cols + sp_cols + f_extra)} columns -> {OUT}")

if __name__ == "__main__":
    prepare_ewadb()

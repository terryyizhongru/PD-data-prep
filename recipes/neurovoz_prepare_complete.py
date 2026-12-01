#!/usr/bin/env python3
"""
NeuroVoz preparation for the complete metadata table.
"""
import csv
from pathlib import Path

META = Path("data/standardised/NEUROVOZ/metadata")
FULL = Path("data/processed/NEUROVOZ/metadata/neurovoz_full.csv")
OUT = Path("data/processed/NEUROVOZ/metadata/neurovoz_complete.csv")
NULL = "null"
SKIP = {"ID", "Group", "Audio", "AudioPath", "text_patient_id"}
RENAME = {"Diagnosis": "Diagnosis_detail"}

def clean(value):
    return (value or "").strip() or NULL

def read(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        return reader.fieldnames, list(reader)

def filename(path):
    return path.strip().rsplit("/", 1)[-1]

def add(by_key, cols, key, row):
    """Store a source row under key, with names stripped and renamed."""
    for c, v in row.items():
        c = RENAME.get(c.strip(), c.strip())
        if c in SKIP:
            continue
        if c not in cols:
            cols.append(c)
        by_key.setdefault(key, {})[c] = v

def prepare_neurovoz():
    full_cols, rows = read(FULL)
    cols, by_key = [], {}
    for name in ("metadata_pd.csv", "metadata_hc.csv"):
        for r in read(META / name)[1]:
            add(by_key, cols, filename(r["Audio"]).replace("_ESPONTANEA_", "_FREE_"), r)
    for r in read(META / "audio_features.csv")[1]:
        add(by_key, cols, filename(r["AudioPath"]), r)
    for path in sorted((META / "grbas").glob("*.csv")):
        for r in read(path)[1]:
            add(by_key, cols, r["text_patient_id"].strip(), r)  # no HC_/PD_ prefix

    for row in rows:
        wav = Path(row["Path"]).name
        found = {**by_key[wav], **by_key.get(wav.split("_", 1)[1], {})}
        row.update({c: clean(found.get(c)) for c in cols})

    with open(OUT, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=full_cols + cols, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} rows, {len(full_cols + cols)} columns -> {OUT}")

if __name__ == "__main__":
    prepare_neurovoz()

#!/usr/bin/env python3
"""
Combine the per-dataset complete tables into one; shared columns plus columns
that appear in at least two different datasets and measure the same things.

Reads:
data/processed/<DATASET>/metadata/<dataset>_complete.csv

Writes:
data/processed/complete_metadata.csv
"""
import csv
from collections import Counter
from dataclasses import astuple, dataclass, fields
from pathlib import Path

PROCESSED = Path("data/processed")
OUT = PROCESSED / "complete_metadata.csv"
NULL = "null"
SEX = {"male": "M", "female": "F", "m": "M", "f": "F", "1": "M", "1.0": "M", "0": "F", "0.0": "F"}
MPOWER_YEAR = 2015

@dataclass
class CombinedRow:
    Dataset_name: str
    Speaker_id: str
    Diagnosis: str
    Language: str
    Path: str
    Task: str
    Text: str
    Transcription: str
    Transcription_source: str
    Age: str = NULL
    Sex: str = NULL
    Recording_date: str = NULL
    Years_since_diagnosis: str = NULL
    Hoehn_Yahr: str = NULL

COLUMNS = [fld.name for fld in fields(CombinedRow)]
SHARED, COMPLETE = COLUMNS[:9], COLUMNS[9:]

# ---------------------------------------------------------------------------
# Value coding
# ---------------------------------------------------------------------------

def num(v):
    """Number without trailing .0 (2.0 -> 2, 1.5 stays)."""
    return NULL if v == NULL else f"{float(v):g}"

def sex(v):
    return SEX.get(v.lower(), NULL)

def month(v):
    """ISO date or timestamp -> YYYY-MM."""
    return NULL if v == NULL else v[:7]

def mpower_years(r):
    """2015 - diagnosis year; null for HC and for a diagnosis year before birth."""
    year, age = r["demo_diagnosis-year"], r["demo_age"]
    if r["Diagnosis"] != "PD" or year == NULL:
        return NULL
    if age != NULL and int(year) < MPOWER_YEAR - int(age):
        return NULL
    return num(MPOWER_YEAR - int(year))

# per dataset: the combined columns it has; the rest stay null
MAP = {
    "ewadb": lambda r: dict(Age=num(r["AGE"]), Sex=sex(r["SEX"]), Recording_date=month(r["RECORDED"])),
    "mpower": lambda r: dict(Age=num(r["demo_age"]), Sex=sex(r["demo_gender"]),
                             Recording_date=month(r["audio_createdOn_utc"]),
                             Years_since_diagnosis=mpower_years(r)),
    "pcgita": lambda r: dict(Age=num(r["AGE"]), Sex=sex(r["SEX"]),
                             Years_since_diagnosis=num(r["time after diagnosis"]),
                             Hoehn_Yahr=num(r["H/Y"])),
    "neurovoz": lambda r: dict(Age=num(r["Age"]), Sex=sex(r["Sex"]), Recording_date=month(r["Date"]),
                               Years_since_diagnosis=num(r["Time Disease (years)"]),
                               Hoehn_Yahr=num(r["H-Y Stadium"])),
    "sap": lambda r: dict(Recording_date=month(r["Created"])),
}

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def combine():
    rows, filled = Counter(), Counter()
    with open(OUT, "w", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(COLUMNS)
        for path in sorted(PROCESSED.glob("*/metadata/*_complete.csv")):
            ds = path.name.removesuffix("_complete.csv")
            with open(path, encoding="utf-8-sig", newline="") as f:
                for r in csv.DictReader(f):
                    row = CombinedRow(**{c: r[c] for c in SHARED}, **MAP[ds](r))
                    writer.writerow(astuple(row))
                    rows[ds] += 1
                    filled.update((ds, c) for c in COMPLETE if getattr(row, c) != NULL)

    print(f"{sum(rows.values())} rows, {len(COLUMNS)} columns -> {OUT}")
    for ds, n in rows.items():
        print(f"  {ds}: {n} rows; filled: " + ", ".join(f"{c} {filled[ds, c]}" for c in COMPLETE))

if __name__ == "__main__":
    combine()

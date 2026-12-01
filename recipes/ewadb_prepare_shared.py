#!/usr/bin/env python3
"""
EWA-DB preparation for the shared metadata table.

Outputs:
ewadb_shared_v2.csv      Dataset_name, Speaker_id, Diagnosis, Language, Path, Task
ewadb_excluded_v2.csv    reason, item, Speaker_id

"""
import csv
from dataclasses import astuple, dataclass, fields
from pathlib import Path

WAVS = Path("data/processed/EWADB/wavs")
META = Path("data/standardised/EWADB/metadata")
OUT = Path("data/processed/EWADB/metadata/ewadb_shared_v2.csv")
EXCLUDED = Path("data/processed/EWADB/metadata/ewadb_excluded_v2.csv")

DATASET = "EWADB"
LANGUAGE = "Slovak"
SOURCE = "SPEAKERS.TSV"
ID_COLUMN = "SPEAKER_CODE"
DIAGNOSIS_COLUMN = "DIAGNOSIS"
DIAGNOSIS = {"Parkinson": "PD", "Healthy": "HC"}
TASKS = {
    "phonation": "SUSTAINED_VOWELS",
    "pataka": "DDK_ANALYSIS",
    "naming": "NAMING",
    "picture": "PICTURE_DESCRIPTION",
}


@dataclass
class EwadbRow:
    Dataset_name: str
    Speaker_id: str
    Diagnosis: str
    Language: str
    Path: str
    Task: str


@dataclass
class ExcludedRow:
    reason: str
    item: str
    Speaker_id: str


# ---------------------------------------------------------------------------
# Metadata
# ---------------------------------------------------------------------------

def speaker_id(raw):
    """<id> -> EWADB_<id>"""
    raw = (raw or "").strip()
    return f"{DATASET}_{raw}" if raw else ""


def diagnosis(raw):
    """Parkinson -> PD, Healthy -> HC, else kept as it is."""
    raw = (raw or "").strip()
    return DIAGNOSIS.get(raw, raw)


def speaker_code(filename):
    """alwk77p701_naming_akvarium.wav -> alwk77p701"""
    return filename.split("_", 1)[0]


def task(filename):
    """alwk77p701_naming_akvarium.wav -> NAMING"""
    parts = filename.split("_")
    if len(parts) != 3:
        raise SystemExit(f"filename is not <speaker>_<task>_<item>.wav: {filename}")
    if parts[1] not in TASKS:
        raise SystemExit(f"unknown task {parts[1]!r} in {filename}")
    return TASKS[parts[1]]


def load_metadata():
    """SPEAKER_CODE -> Diagnosis, for all consented speakers."""
    info = {}
    with open(META / SOURCE, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, delimiter="\t")
        for col in (ID_COLUMN, DIAGNOSIS_COLUMN):
            if col not in (reader.fieldnames or []):
                raise SystemExit(f"{col!r} not in {reader.fieldnames}")
        for row in reader:
            code = (row[ID_COLUMN] or "").strip()
            if code:
                info[code] = diagnosis(row[DIAGNOSIS_COLUMN])
    return info


# ---------------------------------------------------------------------------
# Rows
# ---------------------------------------------------------------------------

def build_rows(info):
    """Returns (shared rows, excluded rows)."""
    kept, excluded, seen = [], [], set()

    for wav in sorted(WAVS.glob("*.wav")):
        code = speaker_code(wav.name)
        seen.add(code)
        path = f"{WAVS}/{wav.name}"
        if code in info:
            kept.append(
                EwadbRow(
                    Dataset_name=DATASET,
                    Speaker_id=speaker_id(code),
                    Diagnosis=info[code],
                    Language=LANGUAGE,
                    Path=path,
                    Task=task(wav.name),
                )
            )
        else:
            excluded.append(
                ExcludedRow(reason="no_metadata", item=path, Speaker_id=speaker_id(code))
            )

    for code in sorted(set(info) - seen):
        excluded.append(
            ExcludedRow(reason="no_audio", item=code, Speaker_id=speaker_id(code))
        )

    return kept, excluded


def write_csv(path, rows, row_type):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow([fld.name for fld in fields(row_type)])
        writer.writerows(astuple(r) for r in rows)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def prepare_ewadb():
    if not WAVS.is_dir():
        raise SystemExit(f"not found: {WAVS.resolve()}")

    info = load_metadata()
    kept, excluded = build_rows(info)
    write_csv(OUT, kept, EwadbRow)
    write_csv(EXCLUDED, excluded, ExcludedRow)

    no_metadata = sum(r.reason == "no_metadata" for r in excluded)
    no_audio = sum(r.reason == "no_audio" for r in excluded)
    speakers = {r.Speaker_id for r in kept}
    counts = {}
    for r in kept:
        counts[r.Diagnosis] = counts.get(r.Diagnosis, 0) + 1
    tasks = {}
    for r in kept:
        tasks[r.Task] = tasks.get(r.Task, 0) + 1

    print(f"{len(kept)} rows -> {OUT}")
    print(f"{len(excluded)} rows -> {EXCLUDED}")
    print(f"  consented speakers listed:          {len(info)}")
    print(f"  no_metadata (speaker not listed):   {no_metadata}")
    print(f"  no_audio    (listed, no files):     {no_audio} speakers")
    print(f"  distinct speakers kept:             {len(speakers)}")
    print(f"  reconciles: {len(kept)} + {no_metadata} = {len(kept) + no_metadata} wavs on disk")
    print("  diagnosis:")
    for k in sorted(counts, key=lambda k: -counts[k]):
        print(f"      {k:<22} {counts[k]}")
    print("  task:")
    for k, n in sorted(tasks.items()):
        print(f"      {k}: {n}")


if __name__ == "__main__":
    prepare_ewadb()

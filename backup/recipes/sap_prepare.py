#!/usr/bin/env python3
"""
SAP preparation for the shared metadata table.

Outputs:
sap_shared.csv      Dataset_name, Speaker_id, Diagnosis, Language, Path
sap_excluded.csv    reason, item, Speaker_id

"""
import csv
import json
from dataclasses import astuple, dataclass, fields
from pathlib import Path

WAVS = Path("data/processed/SAP/wavs")
META = Path("data/standardised/SAP/metadata")
OUT = Path("data/processed/SAP/metadata/sap_shared.csv")
EXCLUDED = Path("data/processed/SAP/metadata/sap_excluded.csv")

DATASET = "SAP"
LANGUAGE = "English"
ID_FIELD = "Contributor ID"
DIAGNOSIS_FIELD = "Etiology"
DIAGNOSIS = {"Parkinson's Disease": "PD"}


@dataclass
class SapRow:
    Dataset_name: str
    Speaker_id: str
    Diagnosis: str
    Language: str
    Path: str


@dataclass
class ExcludedRow:
    reason: str
    item: str
    Speaker_id: str


# ---------------------------------------------------------------------------
# Metadata
# ---------------------------------------------------------------------------

def speaker_id(raw):
    """<id> -> SAP_<id>"""
    raw = (raw or "").strip()
    return f"{DATASET}_{raw}" if raw else ""


def diagnosis(raw):
    """Parkinson's Disease -> PD, the others kept as is."""
    raw = (raw or "").strip()
    return DIAGNOSIS.get(raw, raw)


def speaker_code(filename):
    """Retrieve contributor GUID"""
    return filename.split("_", 1)[0]


def load_metadata():
    info = {}
    for path in sorted(META.glob("*.json")):
        with open(path, encoding="utf-8") as f:
            j = json.load(f)
        code = (j.get(ID_FIELD) or "").strip()
        if not code:
            raise SystemExit(f"no {ID_FIELD!r} in {path}")
        info[code] = diagnosis(j.get(DIAGNOSIS_FIELD))
    if not info:
        raise SystemExit(f"no contributor jsons in {META.resolve()}")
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
                SapRow(
                    Dataset_name=DATASET,
                    Speaker_id=speaker_id(code),
                    Diagnosis=info[code],
                    Language=LANGUAGE,
                    Path=path,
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

def prepare_sap():
    if not WAVS.is_dir():
        raise SystemExit(f"not found: {WAVS.resolve()}")

    info = load_metadata()
    kept, excluded = build_rows(info)
    write_csv(OUT, kept, SapRow)
    write_csv(EXCLUDED, excluded, ExcludedRow)

    no_metadata = sum(r.reason == "no_metadata" for r in excluded)
    no_audio = sum(r.reason == "no_audio" for r in excluded)
    speakers = {r.Speaker_id for r in kept}
    counts = {}
    for r in kept:
        counts[r.Diagnosis] = counts.get(r.Diagnosis, 0) + 1

    print(f"{len(kept)} rows -> {OUT}")
    print(f"{len(excluded)} rows -> {EXCLUDED}")
    print(f"  contributor jsons read:             {len(info)}")
    print(f"  no_metadata (speaker not listed):   {no_metadata}")
    print(f"  no_audio    (listed, no files):     {no_audio} contributors")
    print(f"  distinct speakers kept:             {len(speakers)}")
    print(f"  reconciles: {len(kept)} + {no_metadata} = {len(kept) + no_metadata} wavs on disk")
    print("  diagnosis:")
    for k in sorted(counts, key=lambda k: -counts[k]):
        print(f"      {k:<22} {counts[k]}")


if __name__ == "__main__":
    prepare_sap()

#!/usr/bin/env python3
"""
mPower preparation for the complete metadata table.

Outputs:
mpower_full.csv      Dataset_name, Speaker_id, Diagnosis, Language, Path, Task, Text,
                     Transcription, Transcription_source
mpower_full_excluded.csv    reason, item, Speaker_id

Anything that could not be matched goes to the excluded table with a reason.
"""
import csv
from dataclasses import astuple, dataclass, fields
from pathlib import Path

WAVS = Path("data/processed/MPOWER/wavs")
META = Path("data/standardised/MPOWER/metadata")
OUT = Path("data/processed/MPOWER/metadata/mpower_full.csv")
EXCLUDED = Path("data/processed/MPOWER/metadata/mpower_full_excluded.csv")

DATASET = "MPOWER"
LANGUAGE = "English"
SOURCE = "audio_with_demo_updrs_complete.csv"
DIAGNOSIS = {"true": "PD", "false": "HC"}
TASK = "SUSTAINED_VOWELS"
TEXT = "/a/"
NULL = "null"

@dataclass
class MpowerRow:
    Dataset_name: str
    Speaker_id: str
    Diagnosis: str
    Language: str
    Path: str
    Task: str
    Text: str
    Transcription: str
    Transcription_source: str

@dataclass
class ExcludedRow:
    reason: str
    item: str
    Speaker_id: str

# ---------------------------------------------------------------------------
# Metadata
# ---------------------------------------------------------------------------

def speaker_id(raw):
    """<id> -> MPOWER_<id>"""
    raw = (raw or "").strip()
    return f"{DATASET}_{raw}" if raw else ""

def diagnosis(raw):
    """demo_professional-diagnosis: true -> PD, false -> HC."""
    raw = (raw or "").strip().lower()
    if raw not in DIAGNOSIS:
        raise SystemExit(f"unmapped demo_professional-diagnosis value: {raw!r}")
    return DIAGNOSIS[raw]

def load_metadata():
    """audio_filename -> (Speaker_id, Diagnosis, audio_filename)."""
    info = {}
    with open(META / SOURCE, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            name = (row.get("audio_filename") or "").strip()
            if name:
                info[name] = (
                    speaker_id(row.get("participantID")),
                    diagnosis(row.get("demo_professional-diagnosis")),
                    name,
                )
    return info

# ---------------------------------------------------------------------------
# Rows
# ---------------------------------------------------------------------------

def build_rows(info):
    """Returns (shared rows, excluded rows)."""
    kept, excluded, on_disk = [], [], set()

    for wav in sorted(WAVS.glob("*.wav")):
        on_disk.add(wav.name)
        path = f"{WAVS}/{wav.name}"
        if wav.name in info:
            speaker, diag, _ = info[wav.name]
            kept.append(
                MpowerRow(
                    Dataset_name=DATASET,
                    Speaker_id=speaker,
                    Diagnosis=diag,
                    Language=LANGUAGE,
                    Path=path,
                    Task=TASK,
                    Text=TEXT,
                    Transcription=NULL,
                    Transcription_source=NULL,
                )
            )
        else:
            excluded.append(
                ExcludedRow(reason="no_metadata", item=path, Speaker_id="")
            )

    for name, (speaker, _, item) in sorted(info.items()):
        if name not in on_disk:
            excluded.append(
                ExcludedRow(reason="no_audio", item=item, Speaker_id=speaker)
            )

    return kept, excluded

def write_csv(path, rows, row_type):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([fld.name for fld in fields(row_type)])
        writer.writerows(astuple(r) for r in rows)

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def prepare_mpower():
    if not WAVS.is_dir():
        raise SystemExit(f"not found: {WAVS.resolve()}")

    info = load_metadata()
    kept, excluded = build_rows(info)
    write_csv(OUT, kept, MpowerRow)
    write_csv(EXCLUDED, excluded, ExcludedRow)

    no_metadata = sum(r.reason == "no_metadata" for r in excluded)
    no_audio = sum(r.reason == "no_audio" for r in excluded)
    speakers = {r.Speaker_id for r in kept}

    print(f"{len(kept)} rows -> {OUT}")
    print(f"{len(excluded)} rows -> {EXCLUDED}")
    print(f"  no_metadata (wav, no metadata row): {no_metadata}")
    print(f"  no_audio    (metadata row, no wav): {no_audio}")
    print(f"  distinct speakers kept:             {len(speakers)}")
    print(f"  reconciles: {len(kept)} + {no_metadata} = {len(kept) + no_metadata} wavs on disk")
    print(f"              {len(kept)} + {no_audio} = {len(kept) + no_audio} metadata rows")


if __name__ == "__main__":
    prepare_mpower()

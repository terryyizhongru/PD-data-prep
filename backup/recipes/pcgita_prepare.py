#!/usr/bin/env python3
"""
PC-GITA preparation for the shared metadata table.

Outputs:
pcgita_shared.csv      Dataset_name, Speaker_id, Diagnosis, Language, Path
pcgita_excluded.csv    reason, item, Speaker_id
"""
import csv
import re
from dataclasses import astuple, dataclass, fields
from pathlib import Path


WAVS = Path("data/processed/PCGITA/wavs")
META = Path("data/standardised/PCGITA/metadata")
OUT = Path("data/processed/PCGITA/metadata/pcgita_shared.csv")
EXCLUDED = Path("data/processed/PCGITA/metadata/pcgita_excluded.csv")

DATASET = "PCGITA"
LANGUAGE = "Spanish (Colombian)"
SOURCE = "PCGITA_metadata.csv"
ID_COLUMN = "RECODING ORIGINAL NAME"
CODE = re.compile(r"^(AVPEPUDEAC?\d{4})")


@dataclass
class PcgitaRow:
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
    """<id> -> PCGITA_<id>"""
    raw = (raw or "").strip()
    return f"{DATASET}_{raw}" if raw else ""


def diagnosis(code):
    """AVPEPUDEAC#### is a control, AVPEPUDEA#### a patient."""
    return "HC" if code.startswith("AVPEPUDEAC") else "PD"


def speaker_code(filename):
    """The AVPEPUDEA(C)#### prefix every PC-GITA filename starts with."""
    m = CODE.match(filename)
    if not m:
        raise SystemExit(f"no speaker code in filename: {filename}")
    return m.group(1)


def load_speakers():
    with open(META / SOURCE, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if ID_COLUMN not in (reader.fieldnames or []):
            raise SystemExit(f"{ID_COLUMN!r} not in {reader.fieldnames}")
        codes = set()
        for row in reader:
            code = (row[ID_COLUMN] or "").strip()
            if code:
                codes.add(code)
    return codes


# ---------------------------------------------------------------------------
# Rows
# ---------------------------------------------------------------------------

def build_rows(in_study):
    """Returns (shared rows, excluded rows)."""
    kept, excluded, seen = [], [], set()

    for wav in sorted(WAVS.glob("*.wav")):
        code = speaker_code(wav.name)
        seen.add(code)
        path = f"{WAVS}/{wav.name}"
        if code in in_study:
            kept.append(
                PcgitaRow(
                    Dataset_name=DATASET,
                    Speaker_id=speaker_id(code),
                    Diagnosis=diagnosis(code),
                    Language=LANGUAGE,
                    Path=path,
                )
            )
        else:
            excluded.append(
                ExcludedRow(reason="no_metadata", item=path, Speaker_id=speaker_id(code))
            )

    for code in sorted(in_study - seen):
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

def prepare_pcgita():
    if not WAVS.is_dir():
        raise SystemExit(f"not found: {WAVS.resolve()}")

    in_study = load_speakers()
    kept, excluded = build_rows(in_study)
    write_csv(OUT, kept, PcgitaRow)
    write_csv(EXCLUDED, excluded, ExcludedRow)

    no_metadata = sum(r.reason == "no_metadata" for r in excluded)
    no_audio = sum(r.reason == "no_audio" for r in excluded)
    speakers = {r.Speaker_id for r in kept}
    dropped = {r.Speaker_id for r in excluded if r.reason == "no_metadata"}

    print(f"{len(kept)} rows -> {OUT}")
    print(f"{len(excluded)} rows -> {EXCLUDED}")
    print(f"  speakers in the metadata:           {len(in_study)}")
    print(f"  no_metadata (speaker not listed):   {no_metadata} files, {len(dropped)} speakers")
    print(f"  no_audio    (listed, no files):     {no_audio}")
    print(f"  distinct speakers kept:             {len(speakers)}")
    print(f"  reconciles: {len(kept)} + {no_metadata} = {len(kept) + no_metadata} wavs on disk")


if __name__ == "__main__":
    prepare_pcgita()

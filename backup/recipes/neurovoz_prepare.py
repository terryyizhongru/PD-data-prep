#!/usr/bin/env python3
"""
NeuroVoz preparation for the shared metadata table.

Outputs:
neurovoz_shared.csv      Dataset_name, Speaker_id, Diagnosis, Language, Path
neurovoz_excluded.csv    reason, item, Speaker_id

There are lines in the metadata that do not have a corresponding .wav file; and there are 
.wav files that do not have a metadata line. All of those are kept in neurovoz_excluded.csv
"""
import csv
from dataclasses import astuple, dataclass, fields
from pathlib import Path

WAVS = Path("data/processed/NEUROVOZ/wavs")
META = Path("data/standardised/NEUROVOZ/metadata")
OUT = Path("data/processed/NEUROVOZ/metadata/neurovoz_shared.csv")
EXCLUDED = Path("data/processed/NEUROVOZ/metadata/neurovoz_excluded.csv")

DATASET = "NEUROVOZ"
LANGUAGE = "Spanish (Castilian)"
SOURCES = ("metadata_pd.csv", "metadata_hc.csv")


@dataclass
class NeurovozRow:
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
    """<id> -> NEUROVOZ_<id>"""
    raw = (raw or "").strip()
    return f"{DATASET}_{raw}" if raw else ""


def load_metadata():
    """basename of the Audio column -> (Speaker_id, Diagnosis, Audio as written)."""
    info = {}
    for name in SOURCES:
        with open(META / name, encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                audio = (row.get("Audio") or "").strip()
                if audio:
                    info[audio.rsplit("/", 1)[-1]] = (
                        speaker_id(row.get("ID")),
                        (row.get("Group") or "").strip(),
                        audio,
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
            speaker, diagnosis, _ = info[wav.name]
            kept.append(
                NeurovozRow(
                    Dataset_name=DATASET,
                    Speaker_id=speaker,
                    Diagnosis=diagnosis,
                    Language=LANGUAGE,
                    Path=path,
                )
            )
        else:
            excluded.append(
                ExcludedRow(reason="no_metadata", item=path, Speaker_id="")
            )

    for name, (speaker, _, audio) in sorted(info.items()):
        if name not in on_disk:
            excluded.append(
                ExcludedRow(reason="no_audio", item=audio, Speaker_id=speaker)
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

def prepare_neurovoz():
    if not WAVS.is_dir():
        raise SystemExit(f"not found: {WAVS.resolve()}")

    info = load_metadata()
    kept, excluded = build_rows(info)
    write_csv(OUT, kept, NeurovozRow)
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
    prepare_neurovoz()

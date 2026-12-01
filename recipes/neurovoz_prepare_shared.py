#!/usr/bin/env python3
"""
NeuroVoz preparation for the shared metadata table.

Outputs:
neurovoz_shared_v2.csv      Dataset_name, Speaker_id, Diagnosis, Language, Path, Task
neurovoz_excluded_v2.csv    reason, item, Speaker_id

There are lines in the metadata that do not have a corresponding .wav file; and there are 
.wav files that do not have a metadata line. All of those are kept in neurovoz_excluded_v2.csv

The metadata names the spontaneous-speech task ESPONTANEA, the .wav files name it FREE; 
This mismatch was fixed in this version.
"""
import csv
import re
from dataclasses import astuple, dataclass, fields
from pathlib import Path

WAVS = Path("data/processed/NEUROVOZ/wavs")
META = Path("data/standardised/NEUROVOZ/metadata")
OUT = Path("data/processed/NEUROVOZ/metadata/neurovoz_shared_v2.csv")
EXCLUDED = Path("data/processed/NEUROVOZ/metadata/neurovoz_excluded_v2.csv")

DATASET = "NEUROVOZ"
LANGUAGE = "Spanish (Castilian)"
SOURCES = ("metadata_pd.csv", "metadata_hc.csv")

# The 16 listen-and-repeat phrases, named in the filenames by one keyword each.
SENTENCES = (
    "ABLANDADA", "ACAMPADA", "BARBAS", "BURRO", "CALLE", "CARMEN", "DIABLO",
    "GANGA", "MANGA", "PAN_VINO", "PATATA_BLANDA", "PERRO", "PETACA_BLANCA",
    "PIDIO", "SOMBRA", "TOMAS",
)
FILENAME = re.compile(r"^(?:HC|PD)_(.+)_\d{4}\.wav$")


@dataclass
class NeurovozRow:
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
    """<id> -> NEUROVOZ_<id>"""
    raw = (raw or "").strip()
    return f"{DATASET}_{raw}" if raw else ""


def task(name):
    """<HC|PD>_<item>_<id>.wav -> the task that item belongs to."""
    m = FILENAME.match(name)
    if not m:
        raise SystemExit(f"filename does not fit <HC|PD>_<item>_<id>.wav: {name}")
    item = m.group(1)
    if re.fullmatch(r"[AEIOU]\d", item):
        return "SUSTAINED_VOWELS"
    if item == "PATAKA":
        return "DDK_ANALYSIS"
    if item == "FREE":
        return "MONOLOGUE"
    if item in SENTENCES:
        return "SENTENCES"
    raise SystemExit(f"unknown item {item!r} in {name}")


def audio_key(audio):
    """The filename the metadata refers to, as the audio folder spells it."""
    return audio.rsplit("/", 1)[-1].replace("_ESPONTANEA_", "_FREE_")


def load_metadata():
    """basename of the Audio column -> (Speaker_id, Diagnosis, Audio as written)."""
    info = {}
    for name in SOURCES:
        with open(META / name, encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                audio = (row.get("Audio") or "").strip()
                if audio:
                    info[audio_key(audio)] = (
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
                    Task=task(wav.name),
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

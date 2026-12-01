#!/usr/bin/env python3
"""
NeuroVoz preparation for the complete metadata table.

Outputs:
neurovoz_full.csv      Dataset_name, Speaker_id, Diagnosis, Language, Path, Task,
                       Text, Transcription, Transcription_source
neurovoz_full_excluded.csv    reason, item, Speaker_id

"""
import csv
import re
from dataclasses import astuple, dataclass, fields
from pathlib import Path

WAVS = Path("data/processed/NEUROVOZ/wavs")
META = Path("data/standardised/NEUROVOZ/metadata")
OUT = Path("data/processed/NEUROVOZ/metadata/neurovoz_full.csv")
EXCLUDED = Path("data/processed/NEUROVOZ/metadata/neurovoz_full_excluded.csv")

DATASET = "NEUROVOZ"
LANGUAGE = "Spanish (Castilian)"
SOURCES = ("metadata_pd.csv", "metadata_hc.csv")

# The 16 listen-and-repeat phrases, keyed by the keyword the filenames use.
# Source: Table 8 of the paper, verbatim;
SENTENCES = {
    "ABLANDADA": "La patata no está bien ablandada", 
    "ACAMPADA": "Mañana vamos de acampada",
    "BARBAS": "Cuando las barbas de tu vecino veas pelar, pon las tuyas a remojar",
    "BURRO": "Burro grande ande o no ande",
    "CALLE": "De la calle VENDRÁ quien de tu casa te ECHARÁ",
    "CARMEN": "Carmen baila el mambo",
    "DIABLO": "Cuando el diablo no sabe qué hacer, con el rabo mata moscas",
    "GANGA": "Esto es una ganga",
    "MANGA": "Juan tira de la manga",
    "PERRO": "Dame pan y llámame perro",
    "PAN_VINO": "Al pan pan y al vino vino",
    "PATATA_BLANDA": "La patata blanda es buena",
    "PETACA_BLANCA": "La petaca blanca es mía",
    "PIDIO": "No pidas a quien PIDIÓ, ni sirvas a quien SIRVIÓ",
    "SOMBRA": "El que a BUEN árbol se arrima, BUENA sombra le cobija",
    "TOMAS": "Tomás tira de la manta",
}
DDK_TEXT = "pa-ta-ka"
TRANSCRIPTIONS = "transcriptions"
MANUAL = "manual"
NULL = "null"
FILENAME = re.compile(r"^(?:HC|PD)_(.+)_\d{4}\.wav$")

@dataclass
class NeurovozRow:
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

def text(name):
    """The words the speaker was asked to produce; empty for the monologue."""
    item = FILENAME.match(name).group(1)
    if re.fullmatch(r"[AEIOU]\d", item):
        return f"/{item[0].lower()}/"
    if item == "PATAKA":
        return DDK_TEXT
    return NULL if item == "FREE" else SENTENCES[item]

def load_transcriptions():
    """<wav name without .wav> -> (transcription, source)."""
    folder = META / TRANSCRIPTIONS
    if not folder.is_dir():
        raise SystemExit(f"not found: {folder.resolve()}")
    return {p.stem: (p.read_text(encoding="utf-8").strip(), MANUAL)
            for p in folder.glob("*.txt")}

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

def build_rows(info, transcriptions):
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
                    Text=text(wav.name),
                    Transcription=transcriptions.get(wav.stem, (NULL, NULL))[0],
                    Transcription_source=transcriptions.get(wav.stem, (NULL, NULL))[1],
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
    kept, excluded = build_rows(info, load_transcriptions())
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

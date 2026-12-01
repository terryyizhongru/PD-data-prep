#!/usr/bin/env python3
"""
PC-GITA preparation for the complete metadata table.

Outputs:
pcgita_full.csv      Dataset_name, Speaker_id, Diagnosis, Language, Path, Task,
                     Text, Transcription, Transcription_source
pcgita_full_excluded.csv    reason, item, Speaker_id
"""
import csv
import re
from dataclasses import astuple, dataclass, fields
from pathlib import Path

WAVS = Path("data/processed/PCGITA/wavs")
META = Path("data/standardised/PCGITA/metadata")
OUT = Path("data/processed/PCGITA/metadata/pcgita_full.csv")
EXCLUDED = Path("data/processed/PCGITA/metadata/pcgita_full_excluded.csv")

DATASET = "PCGITA"
LANGUAGE = "Spanish (Colombian)"
SOURCE = "PCGITA_metadata.csv"
PATHS = "paths.csv"
ROOT = "PC-GITA"
DDK_TEXT = {
    "ka-ka-ka": "ka-ka-ka",
    "pa-pa-pa": "pa-pa-pa",
    "ta-ta-ta": "ta-ta-ta",
    "pakata": "pa-ka-ta",
    "pataka": "pa-ta-ka",
    "petaka": "pe-ta-ka",
}
VOWEL_TASKS = {"Vowels", "modulated vowels"}
SENTENCE_TASKS = {"sentences", "sentences2", "read text"}
NULL = "null"

SENTENCE_TEXT = {
    "micasa": "Mi casa tiene tres cuartos.",
    "omar": "Omar, que vive cerca, trajo miel.",
    "laura": "Laura sube al tren que pasa.",
    "loslibros": "Los libros nuevos no caben en la mesa de la oficina.",
    "rosita": "Rosita Niño, que pinta bien, donó sus cuadros ayer.",
    "luisa": "Luisa Rey compra el colchón duro que tanto le gusta.",
    "viste": "Viste las noticias? Yo vi GANAR la medalla de plata en pesas. Ese muchacho tiene mucha fuerza!",
    "juan": "Juan se ROMPIÓ una PIERNA cuando iba en la MOTO.",
    "triste": "Estoy muy triste, ayer vi MORIR a un amigo.",
    "preocupado": "Estoy muy preocupado, cada vez me es más difícil HABLAR.",
    "ayerfuialmedico": "Ayer fui al médico. Qué le pasa? Me preguntó. Yo le dije: Ay doctor! Donde pongo el dedo me duele. Tiene la uña rota? Sí. Pues ya sabemos qué es. Deje su cheque a la salida.",
}
TASKS = {
    "Vowels": "SUSTAINED_VOWELS",
    "modulated vowels": "MODULATED_SUSTAINED_VOWELS",
    "DDK analysis": "DDK_ANALYSIS",
    "Words": "WORDS",
    "sentences": "SENTENCES",
    "sentences2": "SENTENCES",
    "read text": "READ_TEXT",
    "monologue": "MONOLOGUE",
}
ID_COLUMN = "RECODING ORIGINAL NAME"
CODE = re.compile(r"^(AVPEPUDEAC?\d{4})")

@dataclass
class PcgitaRow:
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

def task(source_path):
    """data/raw/PCGITA/PC-GITA/Words/Sin normalizar/x.wav -> WORDS"""
    parts = source_path.split("/")
    if ROOT not in parts:
        raise SystemExit(f"no {ROOT!r} in source path: {source_path}")
    folder = parts[parts.index(ROOT) + 1]
    if folder not in TASKS:
        raise SystemExit(f"unknown task directory {folder!r} in {source_path}")
    return TASKS[folder]

def text(source_path):
    """The words the speaker was asked to produce, from the source directories."""
    parts = source_path.split("/")
    folder = parts[parts.index(ROOT) + 1]
    middle = parts[parts.index(ROOT) + 2:-1]
    if folder in VOWEL_TASKS:
        vowel = middle[-1]
        if vowel not in ("A", "E", "I", "O", "U"):
            raise SystemExit(f"unexpected vowel directory {vowel!r} in {source_path}")
        return f"/{vowel.lower()}/"
    if folder == "DDK analysis":
        if middle[0] not in DDK_TEXT:
            raise SystemExit(f"unknown ddk directory {middle[0]!r} in {source_path}")
        return DDK_TEXT[middle[0]]
    if folder == "Words":
        return middle[-1]
    if folder in SENTENCE_TASKS:
        key = re.sub(r"^\d+_", "", middle[0])
        if key not in SENTENCE_TEXT:
            raise SystemExit(f"unknown stimulus directory {middle[0]!r} in {source_path}")
        return SENTENCE_TEXT[key]
    return NULL

def load_tasks():
    """flattened filename -> (Task, Text), from the source path recorded per file."""
    tasks = {}
    with open(META / PATHS, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for col in ("filename", "source_path"):
            if col not in (reader.fieldnames or []):
                raise SystemExit(f"{col!r} not in {reader.fieldnames}")
        for row in reader:
            name = (row["filename"] or "").strip()
            if name:
                source = row["source_path"] or ""
                tasks[name] = (task(source), text(source))
    if not tasks:
        raise SystemExit(f"no rows in {(META / PATHS).resolve()}")
    return tasks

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

def build_rows(in_study, tasks):
    """Returns (shared rows, excluded rows)."""
    kept, excluded, seen = [], [], set()

    for wav in sorted(WAVS.glob("*.wav")):
        code = speaker_code(wav.name)
        seen.add(code)
        path = f"{WAVS}/{wav.name}"
        if code in in_study:
            if wav.name not in tasks:
                raise SystemExit(f"not in {PATHS}: {wav.name}")
            row_task, row_text = tasks[wav.name]
            kept.append(
                PcgitaRow(
                    Dataset_name=DATASET,
                    Speaker_id=speaker_id(code),
                    Diagnosis=diagnosis(code),
                    Language=LANGUAGE,
                    Path=path,
                    Task=row_task,
                    Text=row_text,
                    Transcription=NULL,
                    Transcription_source=NULL,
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
    tasks = load_tasks()
    kept, excluded = build_rows(in_study, tasks)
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
    by_task = {}
    for r in kept:
        by_task[r.Task] = by_task.get(r.Task, 0) + 1
    print("  task:")
    for k, n in sorted(by_task.items()):
        print(f"      {k}: {n}")

if __name__ == "__main__":
    prepare_pcgita()

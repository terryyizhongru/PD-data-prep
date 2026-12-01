# Notes on the pipeline (handover, 2026-12-01)

Additions to `pipeline.md`, written at the close of the student-assistant project (ended 2026-11-30). This file records decisions, caveats and the state of the code that `pipeline.md` does not cover. `pipeline.md` stays the main description.

## 1. State of the code

- The folders `scripts/` and `recipes/` hold only the code that `pipeline.md` uses, plus `scripts/pcgita/xlsx_to_csv.py` (see section 3).
- Earlier versions and one-off scripts were moved to `backup/` on 2026-12-01. Nothing in the current pipeline imports or calls them.

  | file in `backup/` | what it was |
  |---|---|
  | `recipes/<ds>_prepare.py` (5) | first version of the shared recipes, without `Task`; wrote `<ds>_shared.csv`, `<ds>_excluded.csv` |
  | `recipes/combine_shared_no_task.py` | combine for that first version; wrote `shared_metadata_no_task.csv` |
  | `recipes/filter_pdhc.py` | PD/HC filter of `shared_metadata_no_task.csv`; wrote `shared_metadata_no_task_pdhc.csv` |
  | `scripts/chunk_ewadb.py`, `scripts/chunk_sap.py` | dataset copies of `chunk_wavs.py` (EWA-DB 16 chunks; SAP 24 chunks on scratch) |

- **The current pipeline has no PD/HC filter.** `filter_pdhc.py` only reads the old table without `Task`. A PD/HC table with `Task` (including ICEBERG) is `terryyizhong/data/merged/shared_metadata_pdhc.csv`.
- **Outputs of the first version are still in `data/processed/` and were not deleted.** They are `shared_metadata_no_task*.csv`, `<DS>/metadata/<ds>_shared.csv` and `<ds>_excluded.csv`; the current ones end in `_v2`. Other outputs:
  - `columns_merged.csv` is a column inventory of all source metadata (dataset, source file, column, % filled, values). It was written on 2026-11-25, and no script in the pipeline produces it.
  - `<ds>_full_excluded.csv` (EWA-DB, mPower, SAP) lists the rows the full recipe could not match.
  - `sap_full_prompts_removed.csv` lists the prompts removed from SAP transcriptions.
- The dataloader and the one-epoch test run were dropped from the project scope (2026-12-01).

## 2. Where each dataset's task names come from

`pipeline.md` §5 gives the mapping. The original names come from different places:

| dataset | source of the original task name |
|---|---|
| EWA-DB | the filename, `<speaker>_<task>_<item>.wav` |
| mPower | none; the protocol has one task (sustained /a/), so every recording is `SUSTAINED_VOWELS` |
| NeuroVoz | the filename, `<HC\|PD>_<item>_<id>.wav`. The 16 sentence keywords (ABLANDADA, ACAMPADA, …) are listed in `neurovoz_prepare_shared.py`, and the full sentence of each is in `Text`. The metadata calls the free-speech task ESPONTANEA, while the files say FREE |
| PC-GITA | the original folder name, read from `source_path` in `standardised/PCGITA/metadata/paths.csv` |
| SAP | the per-prompt field `Category Description` in the contributor JSON files; this is the only dataset with task names in its metadata |

Diagnosis sources:
- EWA-DB: `DIAGNOSIS` in `SPEAKERS.TSV`.
- mPower: `demo_professional-diagnosis` (true → PD, false → HC); this is self-reported in the app.
- NeuroVoz: which metadata file the speaker is in (`metadata_pd.csv` or `metadata_hc.csv`).
- PC-GITA: the metadata code.
- SAP: `Etiology`.

## 3. Decisions and caveats not in `pipeline.md`

**SAP train/dev split.** `sap_complete.csv` has a column `Split` with values `Train` and `Dev`, taken from the original SAP folder names. It is not in the shared or combined tables.

**PC-GITA metadata conversion is a required step.** The PC-GITA recipes read `standardised/PCGITA/metadata/PCGITA_metadata.csv`, which `scripts/pcgita/xlsx_to_csv.py` makes from the delivered `Copia de PCGITA_metadata.xlsx` (first sheet, `PD+HC`). Run it after `standardise_pcgita.py`. Its source path pointed to a file that does not exist. It was corrected on 2026-12-01, and a run with the corrected path reproduces the existing CSV byte for byte.

**Exclusion.** The pipeline excludes only recordings without metadata and metadata rows without a recording. Everything else is kept, including:
- **EWA-DB `INCLUSIVE_CRITERIA` = False** (README: "fulfils the inclusion criteria"). This covers 325 of the 863 HC, all with MoCA < 26 (median 24), and also 30 Alzheimer, 3 PD, 1 MCI and 1 Alzheimer-Parkinson speakers. Two HC have MoCA 1. Analyses that need cognitively normal controls must filter on this column (in `ewadb_complete.csv` only).
- **EWA-DB `LOW_QUALITY` = True** ("acoustically unsatisfactory"): 164 HC, 6 PD, 10 Alzheimer, 1 MCI.
- **mPower self-report inconsistencies.** 54 of 3,986 HC chose a "before / after Parkinson medication" timepoint at least once. 60 of 970 PD answered both "I don't take Parkinson medications" and a medication timepoint. A few diagnosis years imply onset in childhood (e.g. age 18, diagnosed at 12–14).
- **PC-GITA durations.** Four PD speakers have 37–43 years since diagnosis, which implies onset in childhood or early adulthood. The values match the source file. Speaker ids are in the EarlyPD data notes, not here, so that this repository holds no per-speaker data.

**Text is `null` for free speech by design.** `Text` is the target text, so picture description (EWA-DB) and monologues (NeuroVoz, PC-GITA, SAP) have none. What was said is in `Transcription`, except for the PC-GITA monologue. A copy with a prompt label in these rows (picture id, SAP question, "FREE", "Monologo") is `terryyizhong/data/full_metadata_v2.csv`.

**mPower `Years_since_diagnosis`** uses 2015 as the recording year. All mPower recordings in the tables are from 2015 (checked).

**Speaker-level consistency (checked 2026-11-27).** Diagnosis, Sex, Language and Age are the same in every row of a speaker in every dataset. NeuroVoz's raw metadata has one row per recording, but all speaker fields are constant within an ID.

## 4. Chunked conversion: reuse and caveats

The method in `pipeline.md` §4 is reproducible for a new dataset. Change `SRC`, `DEST` and `N` at the top of `chunk_wavs.py`, and `N`, `OUT` and the chunk path in a copy of `prep_mpower.sh` (tested 2026-12-01 on a dummy folder). Points to watch:

- **File count.** The chunk folders hold one link per recording, which doubles the file count of the dataset while they exist. The project has an inode limit (about 1.19 M soft), so for a large dataset put the chunks on scratch, as SAP did, or delete `standardised/<DS>/wavs/` and the chunks right after conversion.
- **Scratch is purged.** `/scratch-shared` deletes files after about 14 days. `data/standardised/SAP/wavs` is a link to `/scratch-shared/yzhong/SAP/wavs`, which has been purged (290 files left). The processed SAP audio (346,034 files) is complete. Redoing SAP from step 1 needs `standardise_sap.py` (writes to scratch) and a SAP copy of `chunk_wavs.py` (the old one is `backup/scripts/chunk_sap.py`).
- **No automatic requeue.** Since 2026-11-27 Snellius no longer requeues a job after a node failure. Check with `sacct` that the conversion job ended `COMPLETED`; `prep_<ds>.sh` merges only when every chunk succeeds.
- **A simpler alternative**, used for ICEBERG (`terryyizhong/code/iceberg_prep/prepare_audio_iceberg.sbatch`), runs the same SoX command per file with `xargs -P` and needs no chunk folders. It is also incremental: only files not yet converted are processed.

## 5. ICEBERG (added outside this pipeline)

ICEBERG was prepared with the same steps and coding rules, but in `terryyizhong/code/iceberg_prep/`, because the data agreement keeps it under `terryyizhong/`. Its tables are in `terryyizhong/data/iceberg/processed/metadata/`. Merged tables of the five datasets plus ICEBERG are in `terryyizhong/data/merged/` (`data/processed/` is unchanged). Decisions and caveats are in the EarlyPD docs repository, `data-notes-en.md`.

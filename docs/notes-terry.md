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
- `scripts/stats_report.py` (added 2026-12-01) prints the dataset statistics of section 6 from the combined table and the wav headers.
- Not done from the project plan (2026-09-09):
  - the dataloader and the one-epoch test run (dropped from the scope on 2026-12-01) and the two Whisper baselines;
  - the original recording conditions (device, environment, original sample rate, bit depth, channels) are in no table;
  - for SAP, the overlap of its prompts with LibriSpeech texts.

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
- **NeuroVoz PD subtypes.** All 53 NeuroVoz PD are `PD`, but `Diagnosis_detail` shows 6 that are not plain Parkinson's disease: 4 parkinsonian syndrome (`sindrome-parkinsoniano`, one with a body-side note), 1 vascular parkinsonism, 1 possible PD. Analyses that need idiopathic PD can filter on `Diagnosis_detail` (in `neurovoz_complete.csv` only).
- **PC-GITA durations.** Four PD speakers have 37–43 years since diagnosis, which implies onset in childhood or early adulthood. The values match the source file. Speaker ids are in the EarlyPD data notes, not here, so that this repository holds no per-speaker data.

**Audio without a table row is kept.** Step 1 does not filter, so every recording was converted, also those without metadata. `processed/<DS>/wavs/` therefore holds more files than the tables (e.g. the 2,172 mPower recordings in `mpower_excluded_v2.csv`). Use the tables as the index of usable recordings. Every `Path` in the tables points to an existing wav (all headers read on 2026-12-01).

**Small fixes made in the recipes and standardise scripts.**
- NeuroVoz: the metadata names the free-speech task ESPONTANEA and the files say FREE. They were matched as the same task (confirmed on 2026-10-21), which recovered 74 recordings. The 73 recordings still excluded belong to speakers with audio but no metadata row.
- NeuroVoz: two speakers in `metadata_hc.csv` have the diagnosis `unknown`, and one `normal-fumador` (smoker); all three are `HC` by the file they are in.
- PC-GITA: one filename existed twice in different raw folders; the second copy was named `AVPEPUDEAC0010bodega_2.wav` (see `paths.csv`).
- EWA-DB: in 2 files the item name had been typed into the transcription field; it was set to `null`, as for all sustained vowels and DDK.
- mPower: HC means `demo_professional-diagnosis` = false. The README says this "does not establish clinically verified complete health"; the paper calls them controls.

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

## 6. Dataset statistics (2026-12-01)

Made with `scripts/stats_report.py` (see its header for the command; reading all wav headers takes about 5 minutes). Covers the five datasets of this pipeline, not ICEBERG; the same tables with ICEBERG are in the EarlyPD data notes. Excluded items are those in `<ds>_excluded_v2.csv`: EWA-DB lists speakers without audio, the others list recordings without metadata.

### Overview

Source: `data/processed/complete_metadata.csv`; durations from the processed wav headers. Hours are total audio length. PD / HC / other = speakers.

| dataset | language | PD | HC | other | speakers | recordings | hours | median rec. (s) | median rec. per speaker | excluded items (reason) |
|---|---|---|---|---|---|---|---|---|---|---|
| EWADB | Slovak | 95 | 863 | 45 | 1,003 | 68,840 | 151.0 | 3.0 | 69 | no_audio 646 |
| MPOWER | English | 970 | 3,986 | 0 | 4,956 | 62,801 | 175.1 | 10.0 | 3 | no_metadata 2,172 |
| NEUROVOZ | Spanish (Castilian) | 53 | 55 | 0 | 108 | 2,903 | 3.8 | 3.5 | 27.5 | no_metadata 73 |
| PCGITA | Spanish (Colombian) | 50 | 50 | 0 | 100 | 6,300 | 5.5 | 1.5 | 63 | no_metadata 114 |
| SAP | English | 281 | 0 | 618 | 899 | 346,034 | 761.3 | 5.6 | 430 | none |
| **total** |  | 1,449 | 4,954 | 663 | 7,066 | 486,878 | 1,096.7 |  |  |  |

### PD and HC: recordings and hours

| dataset | PD recordings | PD hours | HC recordings | HC hours |
|---|---|---|---|---|
| EWADB | 6,516 | 14.7 | 59,286 | 127.8 |
| MPOWER | 39,376 | 109.8 | 23,425 | 65.3 |
| NEUROVOZ | 1,459 | 1.6 | 1,444 | 2.2 |
| PCGITA | 3,149 | 2.8 | 3,151 | 2.7 |
| SAP | 116,721 | 267.2 | 0 | 0.0 |

### Other diagnoses (speakers)

| dataset | diagnosis | speakers | recordings | hours |
|---|---|---|---|---|
| EWADB | Alzheimer | 41 | 2,763 | 7.9 |
| EWADB | MCI | 3 | 207 | 0.5 |
| EWADB | Alzheimer-Parkinson | 1 | 68 | 0.2 |
| SAP | Cerebral Palsy | 190 | 74,898 | 152.1 |
| SAP | ALS | 177 | 63,778 | 159.6 |
| SAP | Down Syndrome | 157 | 57,969 | 110.3 |
| SAP | Stroke | 94 | 32,668 | 72.1 |

### Tasks: recordings (hours)

| task | EWADB | MPOWER | NEUROVOZ | PCGITA | SAP |
|---|---|---|---|---|---|
| DDK_ANALYSIS | 1,002 (2.2) | — | 99 (0.3) | 600 (0.6) | — |
| DIGITAL_ASSISTANT_COMMANDS | — | — | — | — | 256,179 (427.0) |
| MODULATED_SUSTAINED_VOWELS | — | — | — | 500 (0.5) | — |
| MONOLOGUE | — | — | 74 (0.9) | 100 (1.3) | 42,928 (232.8) |
| NAMING | 61,821 (58.7) | — | — | — | — |
| PICTURE_DESCRIPTION | 5,014 (86.1) | — | — | — | — |
| READ_TEXT | — | — | — | 100 (0.5) | — |
| SENTENCES | — | — | 1,695 (1.4) | 1,000 (1.0) | 37,922 (92.3) |
| SUSTAINED_VOWELS | 1,003 (4.0) | 62,801 (175.1) | 1,035 (1.2) | 1,500 (1.1) | — |
| WORDS | — | — | — | 2,500 (0.4) | 9,005 (9.3) |

### Demographics and clinical scores (PD and HC speakers)

Age as mean ± SD [min–max]; Years since diagnosis and Hoehn & Yahr as median [IQR]; n = speakers with a value. — = not available in the dataset.

| dataset | group | speakers | age | female | years since diagnosis | Hoehn & Yahr |
|---|---|---|---|---|---|---|
| EWADB | PD | 95 | 68.1 ± 10.8 [42–91] (n=95) | 42% (n=95) | — | — |
| EWADB | HC | 863 | 66.3 ± 10.8 [20–97] (n=862) | 73% (n=862) |  |  |
| MPOWER | PD | 970 | 60.3 ± 11.0 [18–90] (n=966) | 35% (n=968) | 4 [2–8] (n=955) | — |
| MPOWER | HC | 3986 | 32.7 ± 13.2 [18–90] (n=3963) | 19% (n=3974) |  |  |
| NEUROVOZ | PD | 53 | 71.1 ± 10.7 [41–88] (n=53) | 38% (n=53) | 6 [3–9] (n=48) | 2 [2–2.75] (n=52) |
| NEUROVOZ | HC | 55 | 64.0 ± 10.4 [31–86] (n=53) | 48% (n=54) |  |  |
| PCGITA | PD | 50 | 61.0 ± 9.4 [33–81] (n=50) | 50% (n=50) | 10 [4–14] (n=50) | 2 [2–3] (n=50) |
| PCGITA | HC | 50 | 61.0 ± 9.5 [31–86] (n=50) | 50% (n=50) |  |  |
| SAP | PD | 281 | — | — | — | — |

### SAP split (speakers)

| split | PD | other | total |
|---|---|---|---|
| Train | 246 | 529 | 775 |
| Dev | 35 | 89 | 124 |


# Pipeline documentation

## 1. Description

This pipeline combines five clinical speech datasets for Parkinson's disease (PD) research into one harmonised dataset. It is designed to be extendable, so that new datasets can be added later.

| Dataset | Language |
|---|---|
| NeuroVoz | Spanish (Castilian) |
| PC-GITA | Spanish (Colombian) |
| EWA-DB | Slovak |
| SAP (Speech Accessibility Project) | English |
| mPower | English |

Each dataset originally has its own folder structure, file naming, audio format and metadata layout. The pipeline turns them into:

- **standardised audio**: mono, 16 kHz, 16-bit signed PCM, peak-normalised to −3 dB;
- **three metadata tables**, each built per dataset and then combined across all five:
  - **shared**: `Dataset_name`, `Speaker_id`, `Diagnosis`, `Language`, `Path`, `Task`
  - **full**: shared + `Text`, `Transcription`, `Transcription_source`
  - **complete**: full + the dataset's other metadata. The combined complete table keeps
    the columns of the full table plus only the columns that measure the same thing in at least two
    datasets (right now, these are `Age`, `Sex`, `Recording_date`,
    `Years_since_diagnosis`, `Hoehn_Yahr`).

Decisions and caveats not covered here, and the dataset statistics, are in `notes-terry.md`.

## 2. How it works

```
raw  →  1. standardise  →  2. convert audio  →  3. tables per dataset  →  4. combine
```

1. **Standardise.** Every dataset is organised differently. A script written individually for  each dataset links its recordings into a flat `wavs/` folder with unique filenames, and its metadata files into a `metadata/` folder.
2. **Convert audio.** Every recording in `wavs/` is converted to the standard format and written to `processed/<DS>/wavs/`. 
3. **Metadata tables per dataset.** For each dataset, recipes match every converted recording to its metadata row and write the shared and complete tables. A recording without a metadata row, or a metadata row without a recording, cannot be used and is listed in an `_excluded` file instead.
4. **Combine.** The per-dataset tables are combined into one shared and one complete table for all five datasets.

## 3. Folder structure

Everything is under `/projects/prjs1869/`, and all scripts are run from there.

```
/projects/prjs1869/
├── data-prep/                  
│   ├── scripts/                  steps 1 and 2
│   ├── recipes/                  steps 3 and 4
│   └── docs/                     
├── data/
│   ├── raw/<DS>/                 datasets as received
│   ├── standardised/<DS>/
│   │   ├── metadata/             links to the dataset's metadata files
│   │   └── wavs/                 links to every recording (deleted after step 2, see below)
│   └── processed/
│       ├── <DS>/wavs/            converted audio
│       ├── <DS>/metadata/        per-dataset tables
│       └── *.csv                 combined tables
└── logs/                         
```

`<DS>` is one of `EWADB`, `MPOWER`, `NEUROVOZ`, `PCGITA`, `SAP`.

Some intermediate files were deleted after use to stay under the project's file-count limits, e.g. `standardised/<DS>/wavs/`. All of the deleted files can be restored by rerunning the scripts.

## 4. Steps in detail

### Step 1: standardise

| script | purpose |
|---|---|
| `scripts/standardise_<ds>.py` | Links the dataset into `data/standardised/<DS>/metadata/` and `wavs/`. Where filenames are not unique, the recording is renamed; the original paths are saved in `metadata/paths.csv` in case the original path encoded important information that will later be used in the recipe. |

### Step 2: convert audio

| script | purpose |
|---|---|
| `scripts/prepare_audio.py` | Converts every wav in `--wav-dir` into `--output-dir` with SoX, to the format in section 1. |

```bash
python3 data-prep/scripts/prepare_audio.py \
    --wav-dir    data/standardised/<DS>/wavs \
    --output-dir data/processed/<DS>/wavs
```

- The wavs must be directly inside `--wav-dir`; subfolders are not processed.
- `--output-dir` must not exist yet.
- Filenames are kept, and the original files are not changed.
- SoX must be installed.

#### Large datasets: chunked conversion

`prepare_audio.py` converts one file after another. For the large datasets, the conversion was split into chunks that run in parallel, which keeps `prepare_audio.py` unchanged.

**1. Chunk.** A chunk script splits the dataset's `wavs/` folder into N folders of about equal size (`chunks/00/`, `chunks/01/`, …), by placing links to the recordings into the folders in turn. To preserve space, audio itself is not copied.

The example is `scripts/chunk_wavs.py`, which divided mPower dataset into 24 chunks and wrote them to `data/standardised/MPOWER/chunks/`. This script can be adapted to a different dataset by changing the source and destination directories.

**2. Convert in parallel.** A batch job runs one `prepare_audio.py` per chunk at the same time, each writing to `data/processed/<DS>/chunk_NN/`.  In our example, this is `scripts/prep_mpower.sh`. If every chunk succeeds, it moves all converted files into `data/processed/<DS>/wavs/` and removes the chunk folders. If any chunk fails, it stops without merging; the error is in `logs/`.

mPower example, from `/projects/prjs1869`:

```bash
python3 data-prep/scripts/chunk_wavs.py
sbatch data-prep/scripts/prep_mpower.sh
```

### Step 3: tables per dataset

All written to `data/processed/<DS>/metadata/`.

| recipe | writes |
|---|---|
| `recipes/<ds>_prepare_shared.py` | `<ds>_shared_v2.csv`: the shared table (added `Task` to the original version) |
| `recipes/<ds>_prepare_full.py` | `<ds>_full.csv`: shared + `Text`, `Transcription`, `Transcription_source` |
| `recipes/<ds>_prepare_complete.py` | `<ds>_complete.csv`: the full table + all other metadata of the dataset |

The "full" table is an intermediate step of the complete table. In some cases, the text had to be manually inferred (e.g. from the paper), or the transcription edited. The complete recipe reads the full table and adds all of the remaining columns.

### Step 4: combine

All written to `data/processed/`.

| recipe | writes |
|---|---|
| `recipes/combine_shared.py` | `shared_metadata.csv` |
| `recipes/combine_full.py` | `full_metadata.csv` |
| `recipes/combine_complete.py` | `complete_metadata.csv`: only the columns measuring the same thing in at least two datasets |

## 5. Standardised values

Different datasets sometimes encode the same information differently. These are the manually decided rules that turn each dataset's own values into one shared coding. For consistency and readability, same rules should be extended to the future datasets.

**Missing values** are encoded as `null` everywhere.

### Shared table

| column | rule |
|---|---|
| `Dataset_name` | name of the dataset, in uppercase. E.g. `NEUROVOZ`, `PCGITA`, `EWADB`, `MPOWER`, `SAP` |
| `Speaker_id` | `<Dataset_name>_<the dataset's own speaker id>`, so ids cannot accidentally collide across datasets. |
| `Diagnosis` | Parkinson's Disease and Healthy Control normalised to `PD` and `HC`, as different datasets sometimes used different spelling; other conditions keep their original name (e.g. `ALS`, `Alzheimer`). Finer subtypes are merged into `PD`: all 12 NeuroVoz PD labels (e.g. `enfermedad-parkinson`, `sindrome-parkinsoniano`, `sindrome-parkinson-vascular`) become `PD`, and the original label is kept in `Diagnosis_detail` of `neurovoz_complete.csv`. |
| `Language` | one hardcoded value per dataset (see: table in section 1) |
| `Path` | the converted recording from the processed folder, relative to `/projects/prjs1869`. |
| `Task` | currently consists of `SUSTAINED_VOWELS`, `MODULATED_SUSTAINED_VOWELS`, `DDK_ANALYSIS`, `WORDS`, `SENTENCES`, `READ_TEXT`, `MONOLOGUE`, `NAMING`, `PICTURE_DESCRIPTION`, `DIGITAL_ASSISTANT_COMMANDS`. If the task(s) of a new dataset do not fall into any category listed here, a new one can be made. |

How each dataset's own task names map to `Task`:

| dataset | original → `Task` |
|---|---|
| EWA-DB | `phonation` → `SUSTAINED_VOWELS`; `pataka` → `DDK_ANALYSIS`; `naming` → `NAMING`; `picture` → `PICTURE_DESCRIPTION` |
| mPower | all recordings → `SUSTAINED_VOWELS` |
| NeuroVoz | `A1`–`U3` → `SUSTAINED_VOWELS`; `PATAKA` → `DDK_ANALYSIS`; `FREE` → `MONOLOGUE`; the sentences → `SENTENCES` |
| PC-GITA | `Vowels` → `SUSTAINED_VOWELS`; `modulated vowels` → `MODULATED_SUSTAINED_VOWELS`; `DDK analysis` → `DDK_ANALYSIS`; `Words` → `WORDS`; `sentences`, `sentences2` → `SENTENCES`; `read text` → `READ_TEXT`; `monologue` → `MONOLOGUE` |
| SAP | `Digital Assistant Commands` → `DIGITAL_ASSISTANT_COMMANDS`; `Spontaneous Speech Prompts` → `MONOLOGUE`; `Novel Sentences` → `SENTENCES`; `Non-spontaneous Speech Prompts` → `WORDS` |

### Complete table

The complete table is the shared table plus the columns below.

| column | rule |
|---|---|
| `Text` | what the speaker was asked to say: the vowel for sustained vowels (e.g. `/a/, /i/`), the syllables for DDK (e.g. `pa-ta-ka, pe-ta-ka`), what they read for words and sentences (from the dataset's metadata or paper); `null` for spontaneous speech. The PC-GITA sentences and read text exist only in the paper; they were retyped from it, and the `P:` / `D:` speaker labels of the read-text dialogue were removed. |
| `Transcription` | what was actually said, if the dataset provides it, otherwise `null`. Sustained vowels and DDK have none, because their text is fixed. Prompts written into SAP transcriptions, which are not in the audio, are removed. |
| `Transcription_source` | `manual`, `asr`, or `null` when there is no transcription. Only EWA-DB has both: the manual transcription is used where it exists, and the ASR one otherwise. NeuroVoz and SAP are manual; mPower and PC-GITA have none. |
| all other metadata | per dataset: every other column of the dataset's metadata, with its original name and values |

The combined complete table keeps only the columns that measure the same thing in at
least two datasets, harmonised:

| column | rule |
|---|---|
| `Age` | whole years |
| `Sex` | `M` or `F` |
| `Recording_date` | year and month, `YYYY-MM` |
| `Years_since_diagnosis` | years since PD diagnosis; `null` for controls or different diagnoses |
| `Hoehn_Yahr` | Hoehn & Yahr stage |

Columns that look shared but were left out, because they do not measure the same thing:

- **UPDRS**: mPower has only parts I and II (by the authors, not the complete MDS-UPDRS); for NeuroVoz and PC-GITA the parts included are not stated.
- **Medication state**: one dataset records ON/OFF, another the time relative to the dose.
- **Education** and **occupation**: coded differently across datasets.

These stay in the per-dataset complete tables.

Numbers are written without a trailing `.0` (`2.0` → `2`). A dataset's own missing value markers (e.g. "unknown", "not answered") become `null`.

### Where the combined columns come from

Each cell is the dataset's own column; — means the dataset has no such information and the
value is `null`.

| column | EWA-DB | mPower | NeuroVoz | PC-GITA | SAP |
|---|---|---|---|---|---|
| `Age` | `AGE` | `demo_age` | `Age` | `AGE` | — |
| `Sex` | `SEX` | `demo_gender` | `Sex` | `SEX` | — |
| `Recording_date` | `RECORDED` | `audio_createdOn_utc` | `Date` | — | `Created` |
| `Years_since_diagnosis` | — | 2015 (the year of all its recordings) − `demo_diagnosis-year` | `Time Disease (years)` | `time after diagnosis` | — |
| `Hoehn_Yahr` | — | — | `H-Y Stadium` | `H/Y` | — |

## 6. Adding a new dataset

This walks through adding a new dataset here. `<DS>` refers to the dataset name.

### 0. Raw data

Put the dataset, exactly as downloaded, in `data/raw/<DS>/`.

### 1. Standardise

Make a standardise script in `data-prep/scripts/standardise_<ds>.py`; set its output destination (`DEST = data/standardised/<DS>`) and the list of metadata files. The result must be one flat `wavs/` folder in which every filename is unique. If the dataset's filenames are not unique (e.g. because of nested folders), rename them to avoid collisions when flattening. If wanted or needed, save the original paths in `metadata/paths.csv`.

```bash
python3 data-prep/scripts/standardise_<ds>.py
```

### 2. Convert audio

```bash
python3 data-prep/scripts/prepare_audio.py \
    --wav-dir    data/standardised/<DS>/wavs \
    --output-dir data/processed/<DS>/wavs
```

`--output-dir` must not exist yet. For a large dataset, use chunked conversion instead
(section 4, step 2). Afterwards, `data/standardised/<DS>/wavs/` can be deleted to reduce
file count.

### 3. Tables per dataset

Based on existing scripts of other datasets, make the following scripts:
`recipes/<ds>_prepare_shared.py`, `<ds>_prepare_full.py` and `<ds>_prepare_complete.py`. Set `DATASET = "<DS>"`, the paths, and how the dataset's metadata is read. Then fill the columns following the rules in section 5:

- **shared**: map the dataset's speaker id, diagnosis and task names to the shared
  values. Use an existing `Task` value where one fits, and add a new one only if none does.
- **full**: add `Text`, `Transcription` and `Transcription_source`.
- **complete**: add every other metadata column of the dataset, with its original name
  and values.

The files must be written to `data/processed/<DS>/metadata/` as `<ds>_shared_v2.csv` (First version with the suffix _shared.csv is an initial, now unused shared metadata version that has the `Task` column missing), `<ds>_full.csv` and `<ds>_complete.csv`: the combine scripts find them by these names. The shared and full tables must have exactly the same columns, in the same order, as the other datasets.

```bash
python3 data-prep/recipes/<ds>_prepare_shared.py
python3 data-prep/recipes/<ds>_prepare_full.py
python3 data-prep/recipes/<ds>_prepare_complete.py
```

Additionally, see the `_excluded` files: every recording or metadata row in them is missing from the tables. This is either due to an audio file with missing metadata, or a metadata row with a missing audio file. This is explicitly made for manual inspection and is not used later in the pipeline, so for new datasets, it is optional.

### 4. Combine

`combine_shared.py` and `combine_full.py` need no changes; they include every dataset
whose tables are named as above.

`combine_complete.py` has a list called `MAP` with one line per dataset, saying which of
the dataset's own columns becomes `Age`, `Sex`, `Recording_date`, `Years_since_diagnosis`
or `Hoehn_Yahr` (only columns that measure the same thing). Add a line for the new
dataset.

```bash
python3 data-prep/recipes/combine_shared.py
python3 data-prep/recipes/combine_full.py
python3 data-prep/recipes/combine_complete.py
```
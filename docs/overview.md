# Harmonised Clinical Speech Data for Parkinson's Disease: overview

## Motivation

Speech changes early in Parkinson's disease (PD), which makes speech a promising,
non-invasive signal for detecting it. Training reliable detection models needs more data
than any single clinical dataset provides. Several research datasets exist, but each was
collected in its own way: different languages, recording tasks, file organisation, audio
formats, and different ways of recording diagnosis and clinical information. In this
form, they cannot be used together.

## Goals

- Bring several clinical PD speech datasets into one consistent format, so that they can
  be used together for training and analysis.
- Keep every decision traceable, so that others can understand and check how the data
  were prepared.
- Make the process reusable, so that new datasets can be added in the same way.

## Steps

1. **Collect.** Five datasets in four languages (Spanish, Slovak, English) were obtained
   through research data access applications: NeuroVoz, PC-GITA, EWA-DB, the Speech
   Accessibility Project and mPower.
2. **Organise.** Each dataset was given the same folder structure and consistent file names.
3. **Standardise the audio.** All recordings were converted to the same audio format.
4. **Harmonise the metadata.** The metadata is the information that comes with each
   recording: who the speaker is, their diagnosis, the speaking task, and demographic and
   clinical details. This is the core of the work. The five datasets differ in which
   information they contain and in how they record it, so every piece of information was
   handled in one of three ways:
   - **Shared by all datasets: unified.** Speaker, diagnosis, language and task are present
     everywhere but named and coded differently. For example, one dataset calls a task
     "phonation" and another "Vowels"; both now read "sustained vowels". We also added
     what the speaker was asked to say and, where available, what they actually said.
   - **Shared by some datasets and measuring the same thing: unified and merged.** Age,
     sex, recording date, years since diagnosis and disease stage (Hoehn & Yahr) are
     brought to the same coding, for example sex as M/F and dates as year and month. They
     are merged into the combined table; a dataset without the information has an empty
     value there.
   - **Specific to one dataset, or not comparable across datasets: kept separately.**
     Examples are cognitive test scores in one dataset, or voice quality ratings in
     another. Some information looks shared but measures different things: one dataset
     records only part of a clinical rating scale, and medication state is recorded in
     different ways. All of this is kept unchanged in each dataset's own table, but
     not merged.
5. **Combine and document.** The datasets were merged into combined tables. Every
   decision about the metadata, every exclusion and every known limitation of the data
   was written down, together with instructions for adding a new dataset.

## Output

- A combined resource of about 7,000 speakers (about 1,450 with PD, 4,950 healthy
  controls and 660 with other conditions) and about 1,100 hours of speech.
- Combined tables that describe every recording in the same way across all datasets,
  with the shared metadata unified, plus one table per dataset that keeps all of its
  own metadata.
- Documentation of the process, the decisions and the data caveats, with instructions for
  adding new datasets. The process has since been repeated successfully on a further
  dataset.
- The harmonised data are already used to train speech models for PD detection.

## Funding
This work is part of the project Responsible AI for Voice Diagnostics (RAIVD) with file number NGF.1607.22.013 of the research programme NGF AiNed Fellowship Grants which is (partly) financed by the Dutch Research Council (NWO) under the grant https://doi.org/10.61686/SHJDR83384. It used the Dutch national e-infrastructure with support from SURF Cooperative under grant EINF-10519. The student assistance was funded by a CLS Small
Research Grant (RG2026-24).


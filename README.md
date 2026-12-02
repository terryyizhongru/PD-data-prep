# Harmonised Clinical Speech Data for Parkinson's Disease

## Goal

This repository contains the code and documentation used to bring five clinical speech
datasets on Parkinson's disease (PD), in four languages, into one consistent format: the
same audio format and file organisation, and unified metadata. The
harmonised data serve as training data for speech-based PD detection models. The pipeline
is documented so that new datasets can be added in the same way.

| Dataset | Language |
|---|---|
| NeuroVoz | Spanish (Castilian) |
| PC-GITA | Spanish (Colombian) |
| EWA-DB | Slovak |
| Speech Accessibility Project (SAP) | English |
| mPower | English |

The repository holds code and documentation only. The datasets themselves are not
included; each must be obtained from its provider through their research data access
procedure.

## Documentation

- [Project overview](docs/overview.md): motivation, goals, steps and output, without technical details
- [Pipeline](docs/pipeline.md): how the pipeline works, how to run it, the coding rules, and how to add a new dataset
- [Notes](docs/notes-terry.md): further decisions, data caveats and dataset statistics

## Repository layout

- `scripts/`: standardising the datasets and converting the audio
- `recipes/`: building the metadata tables per dataset and combining them
- `docs/`: documentation
- `backup/`: earlier versions of scripts, kept for reference and not used by the pipeline

## Funding

This work is part of the project Responsible AI for Voice Diagnostics (RAIVD) with file number NGF.1607.22.013 of the research programme NGF AiNed Fellowship Grants which is (partly) financed by the Dutch Research Council (NWO) under the grant https://doi.org/10.61686/SHJDR83384. It used the Dutch national e-infrastructure with support from
SURF Cooperative under grant EINF-10519. The student assistance was funded by a CLS Small
Research Grant (RG2026-24).

## Citation

If you use this repository, please cite it with the "Cite this repository" button on the
GitHub page, or as:

> Mockaitytė, I., Zhong, T. Y., Tejedor-Garcia, C., & Truong, K. P. (2026). *Harmonised
> Clinical Speech Data for Parkinson's Disease* (Version 1.0) [Computer software].
> https://github.com/terryyizhongru/PD-data-prep

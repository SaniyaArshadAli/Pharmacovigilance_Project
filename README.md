# Warfarin safety signals: CB4020 mini-project

## Run
From this folder, using the environment created on this laptop:

```powershell
& "$HOME\.venvs\aip\Scripts\python.exe" run_project.py
```

This runs the notebook and saves its outputs. You can also open `Warfarin_Signal_MiniProject.ipynb`
and choose Run All.
Python 3.10.11 was used; package versions are in `requirements.txt`.

The notebook needs `inputs/`, `results/`, `validation/` and `v1_baseline/` beside it. Keep `results/raw_data.csv`
and `results/search_log.csv` so the abstracts stay the same. Colab has not been tested.

Column meanings are in `DATA_DICTIONARY.md`.

## Streamlit app: https://pharmacovigilanceproject-jgtei7mhdmfnm8airug75p.streamlit.app/ (View the deployed version here)
From this folder:

```powershell
& "$HOME\.venvs\aip\Scripts\python.exe" -m streamlit run streamlit_app.py
```

It opens at http://localhost:8501. Press Ctrl+C in the terminal to stop it. The app only reads the saved files in
`results/`, so run the notebook first if they are missing. It does not download anything or run the model.

Pages: Overview, Ranked signals (with a what-if weight tool), Evidence, Search design, Validation, Method.
Files: `streamlit_app.py`, `app_common.py`, `app_pages/`, `.streamlit/config.toml`.

## Validation (both rounds are complete)
- **Round 1:** `validation/relation_labels.csv` and `ner_labels.csv`, used to score version 1. Version 2 was then
  written from those errors, so its round 1 score is practice fit only.
- **Round 2:** `validation/relation_labels_v2.csv` and `ner_labels_v2.csv`, from new abstracts downloaded after the
  version 2 rules were locked. Blind labelling is not confirmed for this round.
- **Result:** version 2 did not improve on version 1 in round 2, and neither beat the co-occurrence baseline on F1.
  See `Report.pdf` and `results/validation_relation.csv`.
- Do not change the rules or labels to improve these scores. A changed rule would need a new, unseen test set.

`v1_baseline/` holds the earlier version of the rules (`rules_v1.py`) and its saved results. The notebook uses them,
so keep the folder. Do not mix its outputs with the current ones.

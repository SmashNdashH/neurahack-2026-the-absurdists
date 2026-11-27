# NSUCEC NeuraHack 2026: Team The Absurdists

Workspace repository for **The Absurdists** competing in NSUCEC NeuraHack 2026.

## Structure

- `preliminary/`: Preliminary Round (ScamShield BD, multilingual fraud classification) submission package, reproducible notebook (`notebook.ipynb`), documentation (`README.md`), and competition PDFs.
  - Public leaderboard result: `0.99526` (`#2 / 163` teams).
  - See [preliminary/README.md](preliminary/README.md) for architecture details, validation metrics, random seeds, and reproduction steps.
- Final Round (4 December 2026): upcoming work will live alongside `preliminary/` in this repository.

## Excluded from Git

Raw Kaggle CSVs (`test.csv`, `sample_submission.csv`), local `.env` files, and large intermediate prediction CSVs are excluded via `.gitignore`.

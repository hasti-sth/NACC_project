# Statistics Project (Fall 1405): NACC Track C (MRI + UDS)

**Question:** Is living situation (`NACCLIVS`) associated with executive function (`TRAILB`) and with the cortical thickness of selected frontal regions in older adults?
See [`PROJECT_CARD.md`](PROJECT_CARD.md) for the full statistical framework.

## Status
| Phase | Status | Deliverable |
|---|---|---|
| 1 Study, data, descriptive statistics | done | `reports/phase1_report.pdf`, tag `phase-1` |
| 2 Probability | done | `reports/phase2.pdf`, tag `phase-2` |
| 3 Sampling, estimation, inference | done | `reports/phase3.pdf`, tag `phase-3` |
| 4 Regression | - | |
| 5 Robustness and final report | - | |

## Repository structure
```
README.md
PROJECT_CARD.md
requirements.txt / environment.yml
data/                       # raw CSVs are NOT in Git (see data/README.md)
src/
  run_phase1.py             # Phase 1 pipeline: tables + figures
  build_report.py           # builds the Phase 1 PDF
  build_latex.py            # builds the Phase 1 LaTeX report
  run_phase2.py             # Phase 2 pipeline (probability; seed 1405)
  build_report_phase2.py    # builds the Phase 2 LaTeX report
  run_phase3.py             # Phase 3 pipeline (inference; seed 1405)
  build_report_phase3.py    # builds the Phase 3 LaTeX report
notebooks/
  phase1_analysis.ipynb
  phase2_analysis.ipynb
  phase3_analysis.ipynb     # each notebook = same analysis as its run_phaseN.py
figures/                    # fig1-fig13 (Phase 1), p2_fig1-8, p3_fig1-5
reports/
  phase1_report.pdf, phase2.pdf, phase3.pdf
  phase1/ phase2/ phase3/   # tables/ (CSV) and LaTeX sources
```

## Reproducing the analyses
1. Put the delivered CSV files in `data/` (see `data/README.md`).
2. `pip install -r requirements.txt` (or `conda env create -f environment.yml`); SciPy >= 1.10 is needed for Phase 3 (`scipy.stats.bootstrap`, `tukey_hsd`, `alexandergovern`).
3. Run each phase from the repository root:

| Phase | Analysis | Report (LaTeX) | Output |
|---|---|---|---|
| 1 | `python src/run_phase1.py` | `python src/build_report.py` (PDF) or `python src/build_latex.py` | `reports/phase1/tables/`, `figures/fig*.png` |
| 2 | `python src/run_phase2.py` | `python src/build_report_phase2.py` | `reports/phase2/tables/`, `figures/p2_fig*.png` |
| 3 | `python src/run_phase3.py` | `python src/build_report_phase3.py` | `reports/phase3/tables/`, `figures/p3_fig*.png` |

For the LaTeX reports: `cd reports/phaseN && pdflatex phaseN_report.tex` (twice); figures are read from `../../figures/`. Each notebook (`notebooks/phaseN_analysis.ipynb`) can be run top to bottom instead of the script.

Randomness: Phase 1 has none. Phase 2 (random subsets) and Phase 3 (5,000 simulated samples, 10,000 bootstrap resamples) use the fixed seed 1405, so results are identical on every run.

## Tags
`phase-1`, `phase-2`, `phase-3`, `phase-4`, `final-5-phase`

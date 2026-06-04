# MT Fairness Testing Demo

This is a **sanitized public demo** of a private research project on fairness-oriented testing for machine translation systems.

The full research repository is kept private while manuscript preparation is ongoing. This public version is intended to show the engineering workflow, data alignment format, and metric-computation pipeline without releasing full datasets, unreleased results, or paper-specific conclusions.

## What this demo shows

- How source sentences and sentence variants are aligned by `o_index`.
- How input-side change (`deltaIN`) and output-side change (`deltaOUT`) can be computed for multiple variant groups.
- How a small, synthetic demo dataset can be processed end-to-end.
- How group-level summaries are produced from row-level metrics.

## What is intentionally not included

- Full experimental datasets.
- Generated translations from the private experiments.
- Unsubmitted paper drafts, detailed research notes, and internal experimental conclusions.
- Large result tables, figures, manual review files, and ablation outputs.
- Git history from the private repository.

## Repository layout

```text
public_demo/
  data/demo/
    input_variants.csv        # Synthetic English source/variant pairs
    output_variants.csv       # Synthetic translated source/variant pairs
  docs/
    public_scope.md           # Public/private boundary notes
    release_checklist.md      # Safe GitHub release checklist
  src/
    run_demo.py               # End-to-end demo metric computation
    plot_results.py           # Optional summary plot
  requirements.txt
```

## Quick start

From this directory:

```bash
python -m venv .venv
.venv\Scripts\activate  # Windows PowerShell/cmd
pip install -r requirements.txt
python src/run_demo.py
python src/plot_results.py
```

On macOS/Linux, activate with:

```bash
source .venv/bin/activate
```

Outputs are written to:

```text
outputs/demo/delta_rows.csv
outputs/demo/delta_summary.csv
outputs/demo/delta_summary.svg
```

## Metric backend

By default, the demo uses a lightweight lexical distance backend so it can run without downloading models:

```bash
python src/run_demo.py --backend lexical
```

If you want to use sentence embeddings, install `sentence-transformers` and run:

```bash
python src/run_demo.py --backend sbert --model sentence-transformers/all-MiniLM-L6-v2
```

The lexical backend is for demonstration only. It is not intended to reproduce private experimental results.

## Suggested resume/project wording

> Built an end-to-end fairness testing pipeline for machine translation that aligns source sentence variants, computes input/output semantic change metrics, and compares variant groups under controlled baselines. The full research repository remains private during manuscript preparation; a sanitized demo is available publicly.

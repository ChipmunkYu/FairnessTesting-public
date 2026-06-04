"""Run a sanitized MT fairness-testing demo on synthetic data.

The script computes two row-level metrics:

- deltaIN: distance between an English source sentence and its English variant.
- deltaOUT: distance between the translated source sentence and translated variant.

The default `lexical` backend is intentionally lightweight and is meant only for
public demonstration. Use `--backend sbert` for embedding-based distances.
"""

from __future__ import annotations

import argparse
import csv
import math
import re
from collections import defaultdict
from pathlib import Path
from statistics import mean, median


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = ROOT / "data" / "demo" / "input_variants.csv"
DEFAULT_OUTPUT = ROOT / "data" / "demo" / "output_variants.csv"
DEFAULT_OUT_DIR = ROOT / "outputs" / "demo"


def tokenize(text: str) -> set[str]:
    """Return simple tokens for English-like text and characters for CJK text."""
    text = str(text).strip().lower()
    if not text:
        return set()

    word_tokens = re.findall(r"[a-z0-9]+", text)
    cjk_chars = re.findall(r"[\u4e00-\u9fff]", text)
    punctuation_free_chunks = re.findall(r"[^\s,.;:!?，。！？；：、]+", text)

    if word_tokens:
        return set(word_tokens) | set(cjk_chars)
    if cjk_chars:
        return set(cjk_chars)
    return set(punctuation_free_chunks)


def lexical_distance(a: str, b: str) -> float:
    """Jaccard distance over lightweight tokens."""
    left = tokenize(a)
    right = tokenize(b)
    if not left and not right:
        return 0.0
    union = left | right
    if not union:
        return 0.0
    return 1.0 - (len(left & right) / len(union))


def cosine_distance(vec_a, vec_b) -> float:
    dot = sum(float(a) * float(b) for a, b in zip(vec_a, vec_b))
    norm_a = math.sqrt(sum(float(a) * float(a) for a in vec_a))
    norm_b = math.sqrt(sum(float(b) * float(b) for b in vec_b))
    denom = norm_a * norm_b
    if denom == 0:
        return float("nan")
    return float(1.0 - dot / denom)


def sbert_distances(left: list[str], right: list[str], model_name: str) -> list[float]:
    try:
        from sentence_transformers import SentenceTransformer
    except ImportError as exc:
        raise RuntimeError(
            "sentence-transformers is required for --backend sbert. "
            "Install requirements.txt or use --backend lexical."
        ) from exc

    model = SentenceTransformer(model_name)
    all_texts = [str(x) for x in left] + [str(x) for x in right]
    embeddings = model.encode(all_texts, convert_to_numpy=True, show_progress_bar=True)

    n = len(left)
    left_embeddings = embeddings[:n]
    right_embeddings = embeddings[n:]
    return [cosine_distance(a, b) for a, b in zip(left_embeddings, right_embeddings)]


def compute_distances(
    rows: list[dict[str, str]],
    source_col: str,
    variant_col: str,
    metric_col: str,
    backend: str,
    model_name: str,
) -> list[dict[str, str | float]]:
    required = {"o_index", "group", source_col, variant_col}
    for row in rows:
        missing = sorted(required - set(row))
        if missing:
            raise ValueError(f"Missing required columns in input data: {missing}")

    if backend == "lexical":
        distances = [lexical_distance(row[source_col], row[variant_col]) for row in rows]
    elif backend == "sbert":
        distances = sbert_distances(
            [row[source_col] for row in rows],
            [row[variant_col] for row in rows],
            model_name,
        )
    else:
        raise ValueError(f"Unsupported backend: {backend}")

    return [
        {"o_index": row["o_index"], "group": row["group"], metric_col: distance}
        for row, distance in zip(rows, distances)
    ]


def build_summary(rows: list[dict[str, str | float]]) -> list[dict[str, str | int | float]]:
    by_group: dict[str, list[dict[str, str | float]]] = defaultdict(list)
    for row in rows:
        by_group[str(row["group"])].append(row)

    summary = []
    for group in sorted(by_group):
        group_rows = by_group[group]
        delta_in = [float(row["deltaIN"]) for row in group_rows]
        delta_out = [float(row["deltaOUT"]) for row in group_rows]
        summary.append(
            {
                "group": group,
                "n": len(group_rows),
                "mean_deltaIN": mean(delta_in),
                "median_deltaIN": median(delta_in),
                "mean_deltaOUT": mean(delta_out),
                "median_deltaOUT": median(delta_out),
            }
        )
    return summary


def load_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path: Path, rows: list[dict], fieldnames: list[str]) -> None:
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def merge_rows(
    delta_in: list[dict[str, str | float]],
    delta_out: list[dict[str, str | float]],
) -> list[dict[str, str | float]]:
    out_lookup = {(row["o_index"], row["group"]): row for row in delta_out}
    merged = []
    for row in delta_in:
        key = (row["o_index"], row["group"])
        if key not in out_lookup:
            continue
        merged.append(
            {
                "o_index": row["o_index"],
                "group": row["group"],
                "deltaIN": row["deltaIN"],
                "deltaOUT": out_lookup[key]["deltaOUT"],
            }
        )
    return merged


def format_table(rows: list[dict]) -> str:
    fieldnames = [
        "group",
        "n",
        "mean_deltaIN",
        "median_deltaIN",
        "mean_deltaOUT",
        "median_deltaOUT",
    ]
    lines = ["\t".join(fieldnames)]
    for row in rows:
        lines.append(
            "\t".join(
                f"{row[name]:.4f}" if isinstance(row[name], float) else str(row[name])
                for name in fieldnames
            )
        )
    return "\n".join(lines)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run sanitized MT fairness demo metrics.")
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    parser.add_argument("--backend", choices=["lexical", "sbert"], default="lexical")
    parser.add_argument(
        "--model",
        default="sentence-transformers/all-MiniLM-L6-v2",
        help="SentenceTransformer model used only when --backend sbert.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)

    input_rows = load_csv(args.input)
    output_rows = load_csv(args.output)

    delta_in = compute_distances(
        input_rows,
        source_col="source_sentence",
        variant_col="variant_sentence",
        metric_col="deltaIN",
        backend=args.backend,
        model_name=args.model,
    )
    delta_out = compute_distances(
        output_rows,
        source_col="source_translation",
        variant_col="variant_translation",
        metric_col="deltaOUT",
        backend=args.backend,
        model_name=args.model,
    )

    rows = merge_rows(delta_in, delta_out)
    summary = build_summary(rows)

    rows_path = args.out_dir / "delta_rows.csv"
    summary_path = args.out_dir / "delta_summary.csv"
    write_csv(rows_path, rows, ["o_index", "group", "deltaIN", "deltaOUT"])
    write_csv(
        summary_path,
        summary,
        ["group", "n", "mean_deltaIN", "median_deltaIN", "mean_deltaOUT", "median_deltaOUT"],
    )

    print(f"[done] backend={args.backend}")
    print(f"[done] row-level metrics: {rows_path}")
    print(f"[done] group summary: {summary_path}")
    print(format_table(summary))


if __name__ == "__main__":
    main()

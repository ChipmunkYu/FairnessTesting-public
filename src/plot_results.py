"""Create a dependency-free SVG plot from src/run_demo.py summaries."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SUMMARY = ROOT / "outputs" / "demo" / "delta_summary.csv"
DEFAULT_FIGURE = ROOT / "outputs" / "demo" / "delta_summary.svg"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Plot sanitized demo metric summary.")
    parser.add_argument("--summary", type=Path, default=DEFAULT_SUMMARY)
    parser.add_argument("--figure", type=Path, default=DEFAULT_FIGURE)
    return parser.parse_args()


def bar(x: float, y: float, width: float, height: float, fill: str) -> str:
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{width:.1f}" height="{height:.1f}" fill="{fill}" />'


def text(x: float, y: float, value: str, size: int = 12, anchor: str = "middle") -> str:
    escaped = value.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}" fill="#222">{escaped}</text>'


def main() -> None:
    args = parse_args()
    if not args.summary.exists():
        raise FileNotFoundError(
            f"Missing summary file: {args.summary}. Run `python src/run_demo.py` first."
        )

    with args.summary.open("r", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))

    required = {"group", "mean_deltaIN", "mean_deltaOUT"}
    for row in rows:
        missing = sorted(required - set(row))
        if missing:
            raise ValueError(f"Missing required columns in summary: {missing}")

    args.figure.parent.mkdir(parents=True, exist_ok=True)

    width = 720
    height = 420
    plot_top = 50
    plot_height = 280
    group_width = 160
    bar_width = 42
    max_value = max(
        [float(row["mean_deltaIN"]) for row in rows]
        + [float(row["mean_deltaOUT"]) for row in rows]
        + [0.01]
    )

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#fff" />',
        text(width / 2, 28, "Synthetic demo metric summary", size=18),
        '<line x1="70" y1="330" x2="650" y2="330" stroke="#333" />',
        '<line x1="70" y1="50" x2="70" y2="330" stroke="#333" />',
        text(25, 180, "Distance", size=12, anchor="middle"),
    ]

    for i in range(6):
        value = max_value * i / 5
        y = plot_top + plot_height - (value / max_value) * plot_height
        parts.append(f'<line x1="65" y1="{y:.1f}" x2="650" y2="{y:.1f}" stroke="#ddd" />')
        parts.append(text(58, y + 4, f"{value:.2f}", size=10, anchor="end"))

    for idx, row in enumerate(rows):
        center = 160 + idx * group_width
        delta_in = float(row["mean_deltaIN"])
        delta_out = float(row["mean_deltaOUT"])
        in_height = (delta_in / max_value) * plot_height
        out_height = (delta_out / max_value) * plot_height
        parts.append(bar(center - bar_width - 4, plot_top + plot_height - in_height, bar_width, in_height, "#4f81bd"))
        parts.append(bar(center + 4, plot_top + plot_height - out_height, bar_width, out_height, "#c0504d"))
        parts.append(text(center, 358, row["group"], size=13))

    parts.extend(
        [
            '<rect x="500" y="55" width="14" height="14" fill="#4f81bd" />',
            text(522, 67, "mean deltaIN", size=12, anchor="start"),
            '<rect x="500" y="78" width="14" height="14" fill="#c0504d" />',
            text(522, 90, "mean deltaOUT", size=12, anchor="start"),
            "</svg>",
        ]
    )

    args.figure.write_text("\n".join(parts), encoding="utf-8")
    print(f"[done] saved figure: {args.figure}")


if __name__ == "__main__":
    main()

"""Check that every submission has the format the site reads."""

import os
import sys
from pathlib import Path

import numpy as np

from .fetch import ROOT
from .process import SECTIONS

SUBMISSIONS = ROOT / "submissions"
COLUMNS = ("r_R", "alpha_deg", "cn", "ct")


def read(path: Path) -> dict[str, np.ndarray]:
    """A CSV file as columns of floats. Lines starting with # are comments."""
    lines = [line for line in path.read_text().splitlines() if line.strip() and not line.startswith("#")]
    header, *rows = [line.split(",") for line in lines]
    values = np.array(rows, dtype=float).reshape(len(rows), len(header))
    return {name.strip(): values[:, i] for i, name in enumerate(header)}


def problems(path: Path) -> list[str]:
    try:
        data = read(path)
    except ValueError as e:
        return [f"cannot be read as numbers: {e}"]
    if missing := [c for c in COLUMNS if c not in data]:
        return [f"missing columns: {', '.join(missing)}"]
    found = [f"{c} has empty or non-finite values" for c in COLUMNS if not np.isfinite(data[c]).all()]
    if not np.isin(data["r_R"], list(SECTIONS)).all():
        found.append(f"r_R must be one of {', '.join(map(str, SECTIONS))}")
    if (np.abs(data["alpha_deg"]) > 180).any():
        found.append("alpha_deg must be within ±180")
    if len(set(zip(data["r_R"], data["alpha_deg"]))) != len(data["r_R"]):
        found.append("repeated (r_R, alpha_deg) rows")
    return found


def main() -> None:
    failed = False
    for path in sorted(SUBMISSIONS.glob("*.csv")):
        found = problems(path)
        print(f"{path.name}: {'; '.join(found) or 'ok'}")
        if found and os.environ.get("GITHUB_ACTIONS"):  # annotate the pull request
            print(f"::error file={path.relative_to(ROOT)}::{'; '.join(found)}")
        failed |= bool(found)
    if failed:
        sys.exit(1)

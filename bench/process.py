"""Raw data -> results/experiment.csv.

Example: the ECN HAT-25 rotor of IEA Wind Task 18. The normal and tangential force
coefficients (cn, ct) of the non-yawed sessions are averaged in 1 deg bins of angle of attack,
at the three instrumented blade sections.
"""

import numpy as np

from .fetch import ROOT, fetch

OUT = ROOT / "results" / "experiment.csv"
SECTIONS = {0.36: "36", 0.64: "64", 0.82: "82"}  # r/R: channel suffix (r = 5.0, 8.8, 11.3 m of 13.72 m)
EDGES = np.arange(-5.5, 41.0, 1.0)  # bins centred on whole degrees
MIN_SAMPLES = 128  # 1 s at 128 Hz


def main() -> None:
    path = fetch("rottim_prof_merged.csv")
    names = path.open().readline().strip().split(",")
    session = np.loadtxt(path, delimiter=",", skiprows=1, dtype=str,
                         usecols=names.index("MeasurementSession"))
    channels = [f"{q}{s}" for s in SECTIONS.values() for q in ("aST", "cn", "ct")]
    data = np.loadtxt(path, delimiter=",", skiprows=1, usecols=[names.index(c) for c in channels])
    data = data[np.char.startswith(session, "ny")]  # non-yawed sessions only

    lines = ["r_R,alpha_deg,n,cn,cn_std,ct,ct_std"]
    for k, r_R in enumerate(SECTIONS):
        alpha, cn, ct = data[:, 3 * k : 3 * k + 3].T
        bins = np.digitize(alpha, EDGES) - 1
        for b in range(len(EDGES) - 1):
            i = bins == b
            if i.sum() >= MIN_SAMPLES:
                lines.append(f"{r_R:.2f},{EDGES[b] + 0.5:.0f},{i.sum()},{cn[i].mean():.4f},"
                             f"{cn[i].std():.4f},{ct[i].mean():.4f},{ct[i].std():.4f}")
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n")
    print(f"wrote {OUT.relative_to(ROOT)}: {len(lines) - 1} bins")


def read() -> dict[str, np.ndarray]:
    """results/experiment.csv as columns of floats."""
    names = OUT.open().readline().strip().split(",")
    return dict(zip(names, np.loadtxt(OUT, delimiter=",", skiprows=1, ndmin=2).T))

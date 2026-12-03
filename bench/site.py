"""results/ and submissions/ -> _site/: IronLab figures, a metrics table and the page."""

import hashlib
import itertools
import os
import shutil
import tarfile
import urllib.request
from html import escape

import numpy as np

from .check import SUBMISSIONS, columns, load
from .fetch import CACHE, ROOT
from .ironlab import Figure
from .process import SECTIONS
from .process import read as read_experiment

SITE = ROOT / "_site"
IRONLAB = "0.18.0"
IRONLAB_SHA256 = "5f7a9528471226bc8eacf8e142c46eb34c2fc2204411a64f50b150f68bf5414f"
QUANTITIES = {"cn": "$c_n$", "ct": "$c_t$"}
COLOURS = ("#0072b2", "#d55e00", "#009e73", "#cc79a7", "#e69f00", "#56b4e9")  # Okabe-Ito


def main() -> None:
    shutil.rmtree(SITE, ignore_errors=True)
    (SITE / "figures").mkdir(parents=True)
    experiment = read_experiment()
    submissions = [load(path) for path in sorted(SUBMISSIONS.glob("*.json"))]
    models = {s["model"]: columns(s) for s in submissions}

    for q, label in QUANTITIES.items():
        figure(q, label, experiment, models).save(SITE / "figures" / f"{q}.fig.json")

    page = (ROOT / "site" / "index.html").read_text()
    page = page.replace("<!-- metrics -->", table(experiment, models))
    page = page.replace("<!-- setups -->", setups(submissions))
    if repo := os.environ.get("GITHUB_REPOSITORY"):  # set in GitHub Actions
        page = page.replace("<!-- repo -->", f'Source: <a href="https://github.com/{repo}">{repo}</a>.')
    (SITE / "index.html").write_text(page)
    install_ironlab()
    print(f"built {SITE.relative_to(ROOT)}/")


def figure(q: str, label: str, experiment: dict, models: dict) -> Figure:
    fig = Figure(rows=1, cols=len(SECTIONS), width_mm=240, height_mm=80)
    for col, r_R in enumerate(SECTIONS):
        ax = fig.axes(0, col, title=f"$r/R = {r_R:.2f}$", xlabel=r"$\alpha$ (deg)",
                      ylabel=label if col == 0 else None, legend="best" if col == 0 else None)
        e = experiment["r_R"] == r_R
        alpha, mean, std = experiment["alpha_deg"][e], experiment[q][e], experiment[f"{q}_std"][e]
        for bound in (mean - std, mean + std):
            ax.series(alpha, bound, color="#999999", dash="dotted")
        ax.series(alpha, mean, label="Measured, mean ± 1 std", dash="none", marker="circle")
        for (name, model), colour in zip(models.items(), itertools.cycle(COLOURS)):
            m = model["r_R"] == r_R
            order = np.argsort(model["alpha_deg"][m])
            ax.series(model["alpha_deg"][m][order], model[q][m][order], label=name, color=colour, width=1.25)
    return fig


def rms(experiment: dict, model: dict, r_R: float, q: str) -> float | None:
    """RMS difference from the measured mean, over the bins the model covers."""
    e, m = experiment["r_R"] == r_R, model["r_R"] == r_R
    if not m.any():
        return None
    order = np.argsort(model["alpha_deg"][m])
    a, y = model["alpha_deg"][m][order], model[q][m][order]
    inside = (experiment["alpha_deg"][e] >= a[0]) & (experiment["alpha_deg"][e] <= a[-1])
    if not inside.any():
        return None
    diff = np.interp(experiment["alpha_deg"][e][inside], a, y) - experiment[q][e][inside]
    return float(np.sqrt(np.mean(diff**2)))


def table(experiment: dict, models: dict) -> str:
    head = "".join(f"<th>r/R = {r_R:.2f}</th>" for r_R in SECTIONS)
    rows = []
    for name, model in models.items():
        for q in QUANTITIES:
            cells = "".join(f"<td>{'–' if (v := rms(experiment, model, r_R, q)) is None else f'{v:.3f}'}</td>"
                            for r_R in SECTIONS)
            rows.append(f"<tr><td>{escape(name) if q == 'cn' else ''}</td><td>{q}</td>{cells}</tr>")
    return f"<table><tr><th>Model</th><th></th>{head}</tr>{''.join(rows)}</table>"


def setups(submissions: list[dict]) -> str:
    """Each model's code and setup, as submitted."""
    items = []
    for s in submissions:
        code = ""
        if c := s.get("code"):
            name = f'<a href="{escape(c["url"])}">{escape(c["name"])}</a>' if "url" in c else escape(c["name"])
            code = f"{name} {escape(c['version'])}. "
        items.append(f"<dt>{escape(s['model'])}</dt><dd>{code}{escape(s['setup'])}</dd>")
    return f"<dl>{''.join(items)}</dl>"


def install_ironlab() -> None:
    """Unpack the pinned IronLab web bundle into the site, downloading it once."""
    archive = CACHE / f"ironlab-web-{IRONLAB}.tar.gz"
    if not archive.exists():
        CACHE.mkdir(exist_ok=True)
        url = f"https://github.com/thclark/ironlab/releases/download/{IRONLAB}/{archive.name}"
        urllib.request.urlretrieve(url, archive)
    if hashlib.sha256(archive.read_bytes()).hexdigest() != IRONLAB_SHA256:
        archive.unlink()
        raise ValueError(f"{archive.name}: sha256 does not match")
    with tarfile.open(archive) as tar:
        tar.extractall(SITE / "ironlab", filter="data")

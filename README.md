# Benchmark template

Host your benchmark results online. **[See the live example →](https://wedowind.github.io/benchmark-template/)**

## About this example

A minimal open benchmark: raw data on Zenodo, light results and model submissions in Git, and an
interactive comparison on GitHub Pages, drawn with [IronLab](https://ironlab.org).

The example compares the sectional force coefficients measured on the ECN HAT-25 rotor (IEA Wind
Task 18, [doi:10.5281/zenodo.10014602](https://doi.org/10.5281/zenodo.10014602)) with thin aerofoil
theory and with 2D polars from [yFoil](https://github.com/thclark/yfoil).

## How it works

| | |
| --- | --- |
| `data.yaml` | the raw data on Zenodo: the version DOI and md5 of each file |
| `bench/process.py` | raw data → `results/`, small enough to commit |
| `submissions/` | one CSV per model |
| `bench/site.py` | results and submissions → `_site/`: the figures, the metrics and the page in `site/` |

Every pull request checks the submissions and builds the site, and every push to `main` deploys it
to Pages. A pull request that changes `data.yaml` or the processing also reruns the processing from
Zenodo, and fails if `results/` differs from what it commits.

## Run it locally

```sh
uv run bench check
uv run bench site
uv run python -m http.server -d _site   # then open http://localhost:8000
uv run bench process                    # only after changing the processing; downloads the raw data
```

Nothing leaves your machine, so this is also how to compare a model in private.

## Add your model

Add `submissions/<model>.csv` with the columns `r_R`, `alpha_deg`, `cn` and `ct` (`ct` is positive
towards the trailing edge, as measured; see the examples), and open a pull request.

To see it on your fork's own site first, enable the workflows in the fork's Actions tab, and set
Settings → Pages → Source to "GitHub Actions".

## Start a new benchmark

Use this template, then replace `data.yaml`, `bench/process.py`, the figures in `bench/site.py` and
the page in `site/index.html`.

The site build downloads IronLab (AGPL-3.0) as a pinned release and checks its checksum.

"""Download the raw files listed in data.yaml from Zenodo, once, and check their md5."""

import hashlib
import urllib.request
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / ".cache"


def fetch(name: str) -> Path:
    """Local path of a raw file listed in data.yaml, downloaded on first use."""
    for dataset in yaml.safe_load((ROOT / "data.yaml").read_text()).values():
        if name in dataset["files"]:
            break
    else:
        raise KeyError(f"{name} is not listed in data.yaml")
    md5 = dataset["files"][name]
    path = CACHE / md5 / name
    if path.exists():
        return path

    record = dataset["doi"].rsplit(".", 1)[-1]
    url = f"https://zenodo.org/records/{record}/files/{name}?download=1"
    print(f"downloading {url}")
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(name + ".part")
    urllib.request.urlretrieve(url, part)
    with part.open("rb") as f:
        if hashlib.file_digest(f, "md5").hexdigest() != md5:
            part.unlink()
            raise ValueError(f"{name}: md5 does not match data.yaml")
    part.rename(path)
    return path

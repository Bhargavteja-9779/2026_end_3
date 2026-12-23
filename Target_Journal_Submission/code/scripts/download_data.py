#!/usr/bin/env python3
"""Download and prepare the four public benchmark datasets.

Usage:  python scripts/download_data.py --root data_cache [--only gas_drift]

Nothing is redistributed with this repository; each file is fetched from the
public archive named in ``src/data/datasets.SOURCES`` under the licence stated
there.  Re-running is safe: existing files are kept unless --force is given.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

FILES = {
    "gas_drift": [(
        "https://archive.ics.uci.edu/static/public/224/gas+sensor+array+drift+dataset.zip",
        "gas.zip")],
    "austrian_soil": [(
        "https://zenodo.org/records/17941270/files/Austrian%20NIR%20Soil%20Spectral%20Library_V4.xlsx?download=1",
        "soil.xlsx")],
    "quebec_soil": [
        ("https://zenodo.org/records/24120738/files/Spectra.csv?download=1", "Spectra.csv"),
        ("https://zenodo.org/records/24120738/files/Soil_Properties.csv?download=1", "Soil_Properties.csv"),
        ("https://zenodo.org/records/24120738/files/Location_Details.csv?download=1", "Location_Details.csv"),
        ("https://zenodo.org/records/24120738/files/Series_Details.csv?download=1", "Series_Details.csv"),
        ("https://zenodo.org/records/24120738/files/README.txt?download=1", "README.txt"),
    ],
    "sers_devices": [(
        "https://zenodo.org/records/23372983/files/SERS_D2DNet_Dataset.h5?download=1",
        "sers.h5")],
    "neospectra": [(
        "https://zenodo.org/records/7600137/files/"
        "Neospectra_WoodwellKSSL_avg_soil%2Bsite%2BNIR.csv?download=1",
        "neospectra_avg.csv")],
}


def sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def fetch(url: str, dest: str, force: bool = False) -> None:
    if os.path.exists(dest) and not force:
        print(f"  [keep] {dest}")
        return
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    print(f"  [get ] {url}\n     -> {dest}")
    req = urllib.request.Request(url, headers={"User-Agent": "research-agent"})
    with urllib.request.urlopen(req, timeout=600) as r, open(dest, "wb") as fh:
        while True:
            chunk = r.read(1 << 20)
            if not chunk:
                break
            fh.write(chunk)


def prepare_austrian(root: str) -> None:
    """Convert the published xlsx into a compact npz (spectra + metadata)."""
    import numpy as np
    import openpyxl

    src = os.path.join(root, "austrian_soil", "soil.xlsx")
    out = os.path.join(root, "austrian_soil", "austrian_soil.npz")
    if os.path.exists(out):
        print(f"  [keep] {out}")
        return
    wb = openpyxl.load_workbook(src, read_only=True, data_only=True)
    ws = wb["Dataset"]
    it = ws.iter_rows(values_only=True)
    hdr = [str(h).strip() if h is not None else "" for h in next(it)]
    n_meta = 25
    wl = np.array([float(h) for h in hdr[n_meta:]], dtype=np.float64)
    meta_rows, spec_rows = [], []
    for row in it:
        if row is None or row[0] is None:
            continue
        meta_rows.append(row[:n_meta])
        spec_rows.append(row[n_meta:])
    X = np.array([[np.nan if v is None else float(v) for v in r]
                  for r in spec_rows], dtype=np.float32)
    payload = {"X": X, "wl": wl}
    for j, c in enumerate(hdr[:n_meta]):
        col = [r[j] for r in meta_rows]
        try:
            payload[f"meta__{c}"] = np.array(
                [np.nan if v is None else float(v) for v in col], dtype=np.float64)
        except (TypeError, ValueError):
            payload[f"meta__{c}"] = np.array(
                ["" if v is None else str(v) for v in col], dtype=object)
    np.savez_compressed(out, **payload)
    print(f"  [make] {out}  X={X.shape}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default="data_cache")
    ap.add_argument("--only", nargs="*", default=None)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--checksums-only", action="store_true",
                    help="skip downloading; only read what is already cached")
    ap.add_argument("--write-checksums", metavar="PATH", default=None,
                    help="write the checksum record as JSON to this path, so "
                         "that a third party can confirm they obtained the "
                         "same files from the archives")
    a = ap.parse_args()

    keys = a.only or list(FILES)
    if not a.checksums_only:
        for key in keys:
            print(f"[{key}]")
            for url, fname in FILES[key]:
                fetch(url, os.path.join(a.root, key, fname), a.force)
            if key == "austrian_soil":
                prepare_austrian(a.root)

    record = {}
    print("\nchecksums (sha256):")
    for key in keys:
        d = os.path.join(a.root, key)
        for fn in sorted(os.listdir(d)) if os.path.isdir(d) else []:
            fp = os.path.join(d, fn)
            if not os.path.isfile(fp):
                continue
            digest = sha256(fp)
            record[f"{key}/{fn}"] = {"sha256": digest,
                                     "bytes": os.path.getsize(fp)}
            print(f"  {key}/{fn}: {digest[:16]}...  "
                  f"{os.path.getsize(fp)} bytes")
    if a.write_checksums:
        # Files the pipeline derives from a download are marked, so a reader
        # knows which digests they can compare against the archive directly
        # and which depend on this repository's own preparation step.
        derived = {"austrian_soil/austrian_soil.npz"}
        for k in record:
            record[k]["derived_by_this_repository"] = k in derived
        os.makedirs(os.path.dirname(os.path.abspath(a.write_checksums)),
                    exist_ok=True)
        with open(a.write_checksums, "w") as fh:
            json.dump({"files": record,
                       "note": "sha256 of each cached input file. Entries "
                               "marked derived_by_this_repository are produced "
                               "by scripts/download_data.py from the archive "
                               "download and will only match for a reader who "
                               "runs the same preparation step."},
                      fh, indent=1, sort_keys=True)
        print(f"wrote {a.write_checksums}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

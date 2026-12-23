"""Dataset loaders for group-structured analytical-chemistry benchmarks.

Every loader returns a :class:`GroupedDataset` with
``X`` (n x p instrument responses), ``y`` (target), ``groups`` (deployment
group label, e.g. measurement batch / campaign year / instrument / spatial
block) and ``blocks`` (a finer nesting unit such as sampling site, used to
avoid near-duplicate leakage inside a group).

Raw files are **not** redistributed here; ``scripts/download_data.py`` fetches
them from the public repositories listed in ``SOURCES``.
"""
from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass, field
from typing import Dict, Optional

import numpy as np

SOURCES: Dict[str, Dict[str, str]] = {
    "gas_drift": {
        "name": "UCI Gas Sensor Array Drift Dataset",
        "url": "https://archive.ics.uci.edu/static/public/224/gas+sensor+array+drift+dataset.zip",
        "doi": "10.24432/C5MK6M",
        "license": "CC BY 4.0",
        "group_meaning": "measurement batch (10 batches spanning 36 months)",
        "task": "classification",
    },
    "austrian_soil": {
        "name": "Austrian NIR Soil Spectral Library",
        "url": "https://zenodo.org/records/17941270/files/Austrian%20NIR%20Soil%20Spectral%20Library_V4.xlsx?download=1",
        "doi": "10.5281/zenodo.17941270",
        "license": "CC BY 4.0",
        "group_meaning": "sampling campaign year",
        "task": "regression",
    },
    "quebec_soil": {
        "name": "Soil Spectral Library of Quebec (SLiQ)",
        "url": "https://zenodo.org/records/24120738/files/{fname}?download=1",
        "doi": "10.5281/zenodo.24120738",
        "license": "CC BY-SA 4.0",
        "group_meaning": "spatial block (k-means on projected coordinates)",
        "task": "regression",
    },
    "neospectra": {
        "name": "NeoSpectra Handheld NIR Soil Spectral Library (Woodwell/KSSL)",
        "url": ("https://zenodo.org/records/7600137/files/"
                "Neospectra_WoodwellKSSL_avg_soil%2Bsite%2BNIR.csv?download=1"),
        "doi": "10.5281/zenodo.7600137",
        "license": "CC BY 4.0",
        "group_meaning": "handheld NIR spectrometer unit (9 devices)",
        "task": "regression",
    },
    "sers_devices": {
        "name": "Multi-Instrument SERS Dataset",
        "url": "https://zenodo.org/records/23372983/files/SERS_D2DNet_Dataset.h5?download=1",
        "doi": "10.5281/zenodo.23372983",
        "license": "CC BY 4.0",
        "group_meaning": "Raman spectrometer (5 devices)",
        "task": "classification",
    },
}


@dataclass
class GroupedDataset:
    key: str
    X: np.ndarray
    y: np.ndarray
    groups: np.ndarray
    task: str
    target_name: str
    group_meaning: str
    blocks: Optional[np.ndarray] = None
    feature_axis: Optional[np.ndarray] = None
    notes: Dict[str, str] = field(default_factory=dict)

    def __post_init__(self):
        n = self.X.shape[0]
        assert self.y.shape[0] == n and self.groups.shape[0] == n
        if self.blocks is None:
            self.blocks = np.arange(n)
        assert self.blocks.shape[0] == n

    @property
    def n_groups(self) -> int:
        return len(np.unique(self.groups))

    def summary(self) -> Dict[str, object]:
        gs, counts = np.unique(self.groups, return_counts=True)
        out = {
            "key": self.key, "n_samples": int(self.X.shape[0]),
            "n_features": int(self.X.shape[1]), "task": self.task,
            "target": self.target_name, "n_groups": int(len(gs)),
            "group_meaning": self.group_meaning,
            "group_sizes": {str(g): int(c) for g, c in zip(gs, counts)},
            "n_blocks": int(len(np.unique(self.blocks))),
        }
        if self.task == "regression":
            out["target_mean"] = float(np.mean(self.y))
            out["target_sd"] = float(np.std(self.y))
            out["target_range"] = [float(np.min(self.y)), float(np.max(self.y))]
        else:
            cls, cc = np.unique(self.y, return_counts=True)
            out["n_classes"] = int(len(cls))
            out["class_counts"] = {str(c): int(n) for c, n in zip(cls, cc)}
        return out

    def fingerprint(self) -> str:
        h = hashlib.sha256()
        for a in (self.X, self.y.astype(np.float64), self.groups.astype(str)):
            h.update(np.ascontiguousarray(a).tobytes() if a.dtype != object
                     else str(a.tolist()).encode())
        return h.hexdigest()[:16]


# --------------------------------------------------------------------------
# individual loaders
# --------------------------------------------------------------------------

def load_gas_drift(root: str) -> GroupedDataset:
    """10 batches of a 16-sensor metal-oxide array (128 features, 6 analytes)."""
    import zipfile

    zpath = os.path.join(root, "gas_drift", "gas.zip")
    Xs, ys, gs = [], [], []
    with zipfile.ZipFile(zpath) as z:
        for b in range(1, 11):
            with z.open(f"Dataset/batch{b}.dat") as fh:
                for raw in fh.read().decode().splitlines():
                    raw = raw.strip()
                    if not raw:
                        continue
                    parts = raw.split()
                    ys.append(int(float(parts[0].split(";")[0])))
                    vec = np.zeros(128, dtype=np.float64)
                    for tok in parts[1:]:
                        idx, val = tok.split(":")
                        vec[int(idx) - 1] = float(val)
                    Xs.append(vec)
                    gs.append(b)
    X = np.asarray(Xs)
    return GroupedDataset(
        key="gas_drift", X=X, y=np.asarray(ys), groups=np.asarray(gs),
        task="classification", target_name="analyte_class",
        group_meaning=SOURCES["gas_drift"]["group_meaning"],
        notes={"features": "8 features x 16 MOX sensors (steady-state + EMA transients)"},
    )


# Concentration-like soil properties span orders of magnitude and are modelled
# on a log scale, as is standard for soil spectroscopy.  pH is already a
# logarithmic quantity and must not be transformed again; particle-size
# fractions are bounded percentages and are left untransformed.
_NO_LOG_EXACT = ("ph", "clay", "silt", "sand", "cec", "soc_to_clay_ratio",
                 # NeoSpectra/KSSL column names for the same quantities
                 "clay_tot_psa", "silt_tot_psa", "sand_tot_psa",
                 "fine_silt", "medium_silt", "coarse_silt", "fine_sand",
                 "medium_sand", "coarse_sand", "very_fine_sand",
                 "very_coarse_sand", "clay_in_suspension")
_NO_LOG_PREFIX = ("ph_",)


def _LOG_TARGET(target: str) -> bool:
    """Whether this soil property is modelled on a log10 scale.

    Matching is on the whole name or on an explicit "pH_" prefix: a bare "ph"
    prefix would also catch "Phosphorus", which does need the transform.
    """
    t = target.lower()
    return not (t in _NO_LOG_EXACT or t.startswith(_NO_LOG_PREFIX))


def load_austrian_soil(root: str, target: str = "SOC",
                       min_group_n: int = 60,
                       group_by: str = "year") -> GroupedDataset:
    """Austrian NIR soil spectral library.

    ``group_by='year'`` uses the sampling campaign year as the deployment group
    (the primary analysis); ``group_by='zone'`` uses the Metzger environmental
    zone, a geographic rather than temporal shift, used as a robustness check.
    """
    npz = np.load(os.path.join(root, "austrian_soil", "austrian_soil.npz"),
                  allow_pickle=True)
    X = npz["X"].astype(np.float64)
    wl = npz["wl"]
    y = npz[f"meta__{target}"].astype(np.float64)
    year = npz["meta__Sampling_year"]
    site = npz["meta__Experiment_number"].astype(np.float64)

    zone = npz["meta__Environmental_zone"]
    ok = np.isfinite(y) & np.isfinite(site)
    yr_str = np.array([str(v) for v in year])
    zn_str = np.array([str(v) for v in zone])
    ok &= np.array([s.isdigit() for s in yr_str])
    if group_by == "zone":
        ok &= ~np.isin(zn_str, ["", "Unknown"])
    X, y, yr_str, zn_str, site = X[ok], y[ok], yr_str[ok], zn_str[ok], site[ok]

    grp = yr_str if group_by == "year" else zn_str
    ug, cg = np.unique(grp, return_counts=True)
    keep = set(ug[cg >= min_group_n])
    m = np.array([s in keep for s in grp])
    X, y, grp, site = X[m], y[m], grp[m], site[m]

    # log-transform strongly right-skewed SOC, standard in soil spectroscopy
    notes = {"spectral_range_nm": "680-2500 @ 1 nm", "group_by": group_by}
    if _LOG_TARGET(target):
        y = np.log10(np.clip(y, 1e-3, None))
        notes["target_transform"] = "log10"
    meaning = (SOURCES["austrian_soil"]["group_meaning"] if group_by == "year"
               else "Metzger environmental zone (geographic shift)")
    return GroupedDataset(
        key="austrian_soil", X=X, y=y, groups=grp, task="regression",
        target_name=target, blocks=site, feature_axis=wl,
        group_meaning=meaning, notes=notes,
    )


def load_quebec_soil(root: str, target: str = "SOM", n_blocks: int = 8,
                     seed: int = 20260101) -> GroupedDataset:
    """Quebec VNIR soil library; groups = spatial blocks (spatial CV)."""
    import csv

    base = os.path.join(root, "quebec_soil")

    def read_csv(fn):
        with open(os.path.join(base, fn), newline="", encoding="utf-8-sig") as fh:
            return list(csv.DictReader(fh))

    spec = read_csv("Spectra.csv")
    props = {r["Sample_ID"]: r for r in read_csv("Soil_Properties.csv")}
    locs = {r["Location_ID"]: r for r in read_csv("Location_Details.csv")}

    wl_keys = [k for k in spec[0] if k and k.startswith("wl_")]
    wl = np.array([float(k[3:]) for k in wl_keys])

    Xs, ys, loc_ids, coords = [], [], [], []
    for r in spec:
        sid, lid = r["Sample_ID"], r["Location_ID"]
        pr, lo = props.get(sid), locs.get(lid)
        if pr is None or lo is None:
            continue
        tv = (pr.get(target) or "").strip()
        xc = (lo.get("X_Coordinate") or "").strip()
        yc = (lo.get("Y_Coordinate") or "").strip()
        if not tv or not xc or not yc:
            continue
        try:
            vals = [float(r[k]) for k in wl_keys]
            tval, xcf, ycf = float(tv), float(xc), float(yc)
        except ValueError:
            continue
        if not np.isfinite(vals).all():
            continue
        if _LOG_TARGET(target) and tval <= 0:
            continue
        Xs.append(vals); ys.append(tval); loc_ids.append(lid)
        coords.append((xcf, ycf))

    X = np.asarray(Xs, dtype=np.float64)
    y = np.asarray(ys, dtype=np.float64)
    if _LOG_TARGET(target):
        y = np.log10(y)
    loc_ids = np.asarray(loc_ids)
    coords = np.asarray(coords, dtype=np.float64)

    # spatial blocks: cluster unique locations, assign all samples of a
    # location to the same block (location is the leakage unit).
    from sklearn.cluster import KMeans
    uniq, inv = np.unique(loc_ids, return_inverse=True)
    uc = np.zeros((len(uniq), 2))
    for i in range(len(uniq)):
        uc[i] = coords[inv == i][0]
    km = KMeans(n_clusters=n_blocks, n_init=10, random_state=seed).fit(uc)
    block_of_loc = km.labels_
    groups = np.array([f"blk{block_of_loc[i]}" for i in inv])

    return GroupedDataset(
        key="quebec_soil", X=X, y=y, groups=groups, task="regression",
        target_name=target, blocks=loc_ids, feature_axis=wl,
        group_meaning=SOURCES["quebec_soil"]["group_meaning"],
        notes={"spectral_range_nm": f"{wl.min():.0f}-{wl.max():.0f}",
               "target_transform": ("log10" if _LOG_TARGET(target)
                                    else "none"),
               "blocking": f"KMeans({n_blocks}) on projected coordinates of unique locations"},
    )


def load_neospectra(root: str, target: str = "eoc_tot_c",
                    min_group_n: int = 60,
                    assignment: str = "balanced") -> GroupedDataset:
    """NeoSpectra handheld NIR soil library; groups = spectrometer units.

    2106 soil samples from the USDA KSSL archive were scanned on nine
    nominally identical low-cost handheld NIR spectrometers, so the deployment
    boundary here is the instrument unit: a calibration built on some devices
    and run on a device it has never seen. That is the situation a laboratory
    faces when it buys another of the same model.

    The library is not a partition: most samples were scanned on several
    devices, so taking the rows as they come would put the same soil in the
    training set and in the held-out group, which is exactly the leakage the
    study is about. Each sample is therefore assigned to exactly ONE device
    before anything else happens, so the groups share no sample. The
    assignment is deterministic and needs no seed: samples are visited in
    order of their identifier and each goes to whichever of the devices that
    measured it currently holds the fewest, ties broken by device name. This
    balances the groups without using the response, the spectra or a random
    number, and it reproduces the realistic case in which each sample is
    measured once, on one of the devices a laboratory owns.

    Because that assignment is a decision and not a property of the data, a
    second admissible assignment is available for a robustness check:
    ``assignment="alternate"`` visits the samples in the reverse order and so
    reaches a different, equally even partition of the same material, still
    deterministic and still blind to the response and the spectra. Sending
    each sample instead to the device holding the *most* was tried and
    rejected: it piles the library onto two devices and leaves too few groups
    to measure anything, so it tests nothing. If a conclusion depends on which
    admissible assignment was taken, the robustness stage will show it.
    """
    if assignment not in ("balanced", "alternate"):
        raise ValueError("assignment must be 'balanced' or 'alternate'")
    import csv

    path = os.path.join(root, "neospectra", "neospectra_avg.csv")
    with open(path, newline="", encoding="utf-8-sig") as fh:
        rows = list(csv.DictReader(fh))
    if not rows:
        raise RuntimeError(f"{path} is empty")

    def _is_wavelength(k: str) -> bool:
        try:
            float(k)
        except (TypeError, ValueError):
            return False
        return True

    wl_keys = [k for k in rows[0] if k and _is_wavelength(k)]
    # the file lists wavelengths from long to short; put them in rising order
    order = np.argsort([float(k) for k in wl_keys])
    wl_keys = [wl_keys[i] for i in order]
    wl = np.array([float(k) for k in wl_keys])

    # one device per soil sample, so that no sample appears in two groups
    scanned: Dict[str, set] = {}
    for r in rows:
        sid = (r.get("kssl_id") or "").strip()
        dev = (r.get("scanner_name") or "").strip()
        if sid and dev:
            scanned.setdefault(sid, set()).add(dev)
    held = {d: 0 for d in sorted({d for v in scanned.values() for d in v})}
    assigned: Dict[str, str] = {}
    visit = sorted(scanned, key=lambda t: (len(t), t))
    if assignment == "alternate":
        visit = visit[::-1]
    for sid in visit:
        cands = sorted(scanned[sid])
        if assignment == "alternate":
            cands = cands[::-1]
        dev = min(cands, key=lambda d: (held[d],))
        assigned[sid] = dev
        held[dev] += 1

    Xs, ys, gs, sids = [], [], [], []
    seen = set()
    for r in rows:
        sid = (r.get("kssl_id") or "").strip()
        dev = (r.get("scanner_name") or "").strip()
        if not sid or assigned.get(sid) != dev or sid in seen:
            continue
        tv = (r.get(target) or "").strip()
        if not tv:
            continue
        try:
            vals = [float(r[k]) for k in wl_keys]
            tval = float(tv)
        except (TypeError, ValueError):
            continue
        if not np.isfinite(vals).all() or not np.isfinite(tval):
            continue
        if _LOG_TARGET(target) and tval <= 0:
            continue
        seen.add(sid)
        Xs.append(vals); ys.append(tval); gs.append(dev); sids.append(sid)

    X = np.asarray(Xs, dtype=np.float64)
    y = np.asarray(ys, dtype=np.float64)
    groups = np.asarray(gs)
    if _LOG_TARGET(target):
        y = np.log10(y)

    keep_groups = {g for g, c in zip(*np.unique(groups, return_counts=True))
                   if c >= min_group_n}
    keep = np.array([g in keep_groups for g in groups])
    X, y, groups = X[keep], y[keep], groups[keep]
    sids = list(np.asarray(sids)[keep])

    return GroupedDataset(
        key="neospectra", X=X, y=y, groups=groups, task="regression",
        target_name=target, blocks=np.asarray(sids), feature_axis=wl,
        group_meaning=SOURCES["neospectra"]["group_meaning"],
        notes={"spectral_range_nm": f"{wl.min():.0f}-{wl.max():.0f}",
               "target_transform": ("log10" if _LOG_TARGET(target)
                                    else "none"),
               "sample_to_device": ("each soil sample assigned to exactly one "
                                    "device, balanced, deterministic"),
               "min_group_n": str(min_group_n)},
    )


def load_sers_devices(root: str) -> GroupedDataset:
    """29,545 SERS spectra of 20 analyte classes on 5 Raman spectrometers."""
    import h5py

    path = os.path.join(root, "sers_devices", "sers.h5")
    Xs, ys, gs = [], [], []
    with h5py.File(path, "r") as f:
        devices = sorted({k.replace("_GT_Labels", "").replace("_GT", "")
                          for k in f.keys()})
        for d in devices:
            X = np.asarray(f[f"{d}_GT"], dtype=np.float64)
            lab = np.asarray(f[f"{d}_GT_Labels"]).astype(int).ravel()
            Xs.append(X); ys.append(lab)
            gs.append(np.array([d] * X.shape[0]))
    X = np.vstack(Xs)
    return GroupedDataset(
        key="sers_devices", X=X, y=np.concatenate(ys),
        groups=np.concatenate(gs), task="classification",
        target_name="analyte_class",
        group_meaning=SOURCES["sers_devices"]["group_meaning"],
        notes={"n_wavenumbers": str(X.shape[1])},
    )


LOADERS = {
    "gas_drift": load_gas_drift,
    "austrian_soil": load_austrian_soil,
    "quebec_soil": load_quebec_soil,
    "sers_devices": load_sers_devices,
    "neospectra": load_neospectra,
}


def load_dataset(key: str, root: str, **kw) -> GroupedDataset:
    if key not in LOADERS:
        raise KeyError(f"unknown dataset {key}; have {sorted(LOADERS)}")
    return LOADERS[key](root, **kw)


def enforce_block_nesting(ds: GroupedDataset) -> GroupedDataset:
    """Drop samples so that every block lies in exactly one group.

    In the Austrian library a sampling site (block) may be revisited in several
    campaign years (groups).  Spectra of the same site in different years are
    near-duplicates, so leaving them in place lets site information cross the
    group boundary and *understates* the between-group shift.  This keeps, for
    each straddling block, only the samples belonging to the group in which that
    block has most samples (ties broken by the first group label).
    """
    keep = np.ones(ds.X.shape[0], dtype=bool)
    for blk in np.unique(ds.blocks):
        bi = np.where(ds.blocks == blk)[0]
        gs = ds.groups[bi]
        ug, counts = np.unique(gs, return_counts=True)
        if len(ug) < 2:
            continue
        winner = ug[int(np.argmax(counts))]
        keep[bi[gs != winner]] = False
    idx = np.where(keep)[0]
    return GroupedDataset(
        key=ds.key, X=ds.X[idx], y=ds.y[idx], groups=ds.groups[idx],
        task=ds.task, target_name=ds.target_name,
        group_meaning=ds.group_meaning, blocks=ds.blocks[idx],
        feature_axis=ds.feature_axis,
        notes={**ds.notes, "block_nesting_enforced": "true",
               "samples_dropped_for_nesting": str(int((~keep).sum()))},
    )


def regroup(ds: GroupedDataset, new_groups: np.ndarray,
            group_meaning: str) -> GroupedDataset:
    """Replace the deployment-group definition (for robustness analyses)."""
    return GroupedDataset(
        key=ds.key, X=ds.X, y=ds.y, groups=np.asarray(new_groups),
        task=ds.task, target_name=ds.target_name, group_meaning=group_meaning,
        blocks=ds.blocks, feature_axis=ds.feature_axis,
        notes={**ds.notes, "regrouped": group_meaning},
    )


def bin_spectra(ds: GroupedDataset, factor: int) -> GroupedDataset:
    """Average adjacent spectral channels (standard NIR/Raman practice).

    Spectra published at 1 nm (NIR) or ~1 cm-1 (Raman) steps are heavily
    oversampled relative to instrumental resolution, so block-averaging is a
    routine preparation step.  It is applied identically to every candidate
    pipeline and every selection rule, so it cannot favour any method; here it
    also bounds the compute budget.
    """
    if factor <= 1:
        return ds
    p = ds.X.shape[1]
    n_bins = p // factor
    if n_bins < 8:
        return ds
    Xc = ds.X[:, : n_bins * factor]
    Xb = Xc.reshape(Xc.shape[0], n_bins, factor).mean(axis=2)
    fa = None
    if ds.feature_axis is not None:
        fc = ds.feature_axis[: n_bins * factor]
        fa = fc.reshape(n_bins, factor).mean(axis=1)
    return GroupedDataset(
        key=ds.key, X=Xb, y=ds.y, groups=ds.groups, task=ds.task,
        target_name=ds.target_name, group_meaning=ds.group_meaning,
        blocks=ds.blocks, feature_axis=fa,
        notes={**ds.notes, "spectral_binning_factor": str(factor),
               "n_features_after_binning": str(n_bins)},
    )


def subsample_grouped(ds: GroupedDataset, n_cap: int, seed: int) -> GroupedDataset:
    """Cap dataset size while preserving group proportions and block integrity.

    Sampling is done at the *block* level so that near-duplicate samples from
    one site/location never straddle the cap.  Applied identically to every
    selection rule and every candidate pipeline, so it cannot favour any
    method; it only bounds the compute budget.
    """
    n = ds.X.shape[0]
    if n <= n_cap:
        return ds
    rng = np.random.default_rng(seed)
    keep = np.zeros(n, dtype=bool)
    for g in np.unique(ds.groups):
        gi = np.where(ds.groups == g)[0]
        quota = max(2, int(round(n_cap * len(gi) / n)))
        blocks = np.unique(ds.blocks[gi])
        rng.shuffle(blocks)
        taken = 0
        for b in blocks:
            bi = gi[ds.blocks[gi] == b]
            if taken >= quota:
                break
            keep[bi] = True
            taken += len(bi)
    idx = np.where(keep)[0]
    return GroupedDataset(
        key=ds.key, X=ds.X[idx], y=ds.y[idx], groups=ds.groups[idx],
        task=ds.task, target_name=ds.target_name,
        group_meaning=ds.group_meaning, blocks=ds.blocks[idx],
        feature_axis=ds.feature_axis,
        notes={**ds.notes, "subsampled_to": str(len(idx)),
               "subsample_seed": str(seed)},
    )

"""The grouping must never place the same physical sample on both sides.

Every claim in this paper rests on a held-out group being genuinely held out.
Four of the five libraries get that for free, because a sample is measured on
one instrument, in one campaign year, at one location.  The NeoSpectra library
does not: most of its soils were scanned on several of the nine handheld units,
so the published records would put the same soil in a training group and in a
held-out group.  The loader assigns each sample to exactly one unit, and that
is a correctness property of the loader, not a detail of the analysis, so it is
tested here rather than asserted in prose.

The test is skipped when the library has not been downloaded, so the suite
still runs on a machine with no data cache.
"""
from __future__ import annotations

import collections
import os

import numpy as np
import pytest

from src.data.datasets import LOADERS, load_dataset

DATA_ROOT = os.environ.get(
    "ACA_DATA_ROOT",
    os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(
        os.path.abspath(__file__)))), "..", "data_cache"))


def _have(name: str, fname: str) -> bool:
    return os.path.exists(os.path.join(DATA_ROOT, name, fname))


needs_neo = pytest.mark.skipif(
    not _have("neospectra", "neospectra_avg.csv"),
    reason="the NeoSpectra library is not in the local data cache")


@needs_neo
@pytest.mark.parametrize("target", ["eoc_tot_c", "ph_h2o", "clay_tot_psa"])
def test_neospectra_groups_share_no_sample(target):
    ds = load_dataset("neospectra", DATA_ROOT, target=target)
    seen = collections.defaultdict(set)
    for b, g in zip(ds.blocks, ds.groups):
        seen[b].add(g)
    shared = {b: gs for b, gs in seen.items() if len(gs) > 1}
    assert not shared, (
        f"{len(shared)} soil samples appear in more than one instrument "
        "group; the held-out group would then share material with training")
    # and the blocks are the sample identifiers, so there is one row per sample
    assert len(seen) == ds.X.shape[0]


@needs_neo
def test_neospectra_wavelengths_ascend():
    """The published file lists channels from long to short wavelength.

    Nothing in the modelling depends on the order, but the preprocessing that
    differentiates or block-averages adjacent channels does, so the loader
    sorts them and this checks that it did.
    """
    ds = load_dataset("neospectra", DATA_ROOT, target="eoc_tot_c")
    wl = np.asarray(ds.feature_axis, dtype=float)
    assert np.all(np.diff(wl) > 0)
    assert 1300.0 < wl[0] < 1400.0 and 2500.0 < wl[-1] < 2600.0


@needs_neo
def test_neospectra_group_sizes():
    ds = load_dataset("neospectra", DATA_ROOT, target="eoc_tot_c")
    _, counts = np.unique(ds.groups, return_counts=True)
    assert len(counts) >= 8
    assert counts.min() >= 60, "a group too small to estimate a loss on"


def test_every_registered_loader_is_documented():
    """A loader with no source record would be undocumented in the paper."""
    from src.data.datasets import SOURCES
    missing = sorted(set(LOADERS) - set(SOURCES))
    assert not missing, f"loaders without a source record: {missing}"
    for key, src in SOURCES.items():
        for field in ("name", "url", "doi", "license", "group_meaning"):
            assert src.get(field), f"{key} has no {field}"


def test_posthoc_reads_only_the_main_run(tmp_path):
    """A post-hoc table must not pool variants with the main run.

    Every stored run lands in one folder, so an analysis that globs it reads
    the robustness variants and the seed replicates too and counts some
    deployment groups several times. That silently inflated n in an earlier
    version of this code, so the filter is pinned here.
    """
    import json as _json
    import sys as _sys

    _sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(
        os.path.abspath(__file__))), "scripts"))
    import posthoc_analyses as ph

    logs = tmp_path / "experiment_logs"
    logs.mkdir()
    (tmp_path / "problem_meta.json").write_text(_json.dumps(
        {"austrian_SOC": {"library": "austrian_soil", "tier": "primary"}}))
    for stem in ("austrian_SOC_seed7",
                 "austrian_soil_austrian_zone_groups_seed7",
                 "austrian_SOC_seedrep_seed7"):
        (logs / f"raw_{stem}.json").write_text(_json.dumps(
            {"seed": 7, "candidate_labels": ["a"], "dataset_summary": {},
             "outer": [{"held_out_group": "g1"}]}))

    got = list(ph._load(str(tmp_path), seed_only=7))
    assert len(got) == 1, (
        "the main-run filter let a variant or a seed replicate through")
    everything = list(ph._load(str(tmp_path), seed_only=7, main_only=False))
    assert len(everything) == 3

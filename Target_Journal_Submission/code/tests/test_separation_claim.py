"""A separation claim must follow the measurement, not precede it.

Section 3.1 quotes nearest-neighbour distances within and across measurement
groups for each library. The sentence used to assert, for every library alike,
that the distances confirm the grouping separates the data - including for the
one library whose across-group distance is *smaller* than its within-group
distance, where the quoted numbers contradict the claim made from them. These
tests pin the conditional wording that replaced it.
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

from manuscript_text import _separation_sentence       # noqa: E402


def _la(within, matched, raw=None):
    return {"median_nn_distance_within_group": within,
            "median_nn_distance_across_groups": raw if raw is not None
            else matched,
            "median_nn_distance_across_groups_size_matched": matched,
            "nn_separation_ratio_size_matched": matched / within}


def test_clear_separation_is_claimed():
    la = _la(0.73, 3.37, raw=2.49)
    txt = _separation_sentence(la)
    assert "separates the data rather than partitioning it arbitrarily" in txt
    assert f"{la['nn_separation_ratio_size_matched']:.2f}" in txt


def test_marginal_separation_is_not_overclaimed():
    txt = _separation_sentence(_la(1.02, 1.24, raw=0.68))
    assert "separates the data rather than partitioning it arbitrarily" not in txt
    assert "barely" in txt
    assert "instrument response" in txt
    # both figures must be visible, so the reader can see the correction
    assert "0.68" in txt and "1.24" in txt


def test_absence_of_separation_is_stated_plainly():
    txt = _separation_sentence(_la(1.00, 0.80, raw=0.70))
    assert "below one" in txt
    assert "no evidence of" in txt
    assert "separates the data rather than partitioning it arbitrarily" not in txt


def test_every_shipped_library_claim_matches_its_own_numbers():
    """The claim in the built manuscript must agree with the stored ratio."""
    import json
    here = os.path.dirname(__file__)
    path = os.path.join(here, "..", "..", "results", "dataset_inventory.json")
    if not os.path.exists(path):
        return
    with open(path) as fh:
        inv = json.load(fh)
    for key, rec in inv.items():
        la = rec.get("leakage_audit", rec)
        if la.get("nn_separation_ratio_size_matched") is None:
            continue
        txt = _separation_sentence(la)
        r = la["nn_separation_ratio_size_matched"]
        claims = "separates the data rather than partitioning it arbitrarily" in txt
        assert claims == (r >= 1.3), (
            f"{key}: ratio {r:.2f} but separation claimed={claims}")
        if r < 1.0:
            assert "no evidence of" in txt, key

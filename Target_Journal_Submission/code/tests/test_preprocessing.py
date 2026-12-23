"""Correctness of the chemometric preprocessing transformers."""
import numpy as np
import pytest

from src.preprocessing.chemometrics import (PREPROCESSOR_NAMES, MSC, SNV,
                                            FirstDerivative, make_preprocessor)

rng = np.random.default_rng(0)


def test_snv_centres_and_scales_each_spectrum():
    """Each spectrum is centred and scaled to unit (population) variance.

    The implementation follows the ddof=0 convention; the choice is a constant
    per-row factor of sqrt(p/(p-1)) and is immaterial once columns are centred
    or autoscaled, but the test pins it down so it cannot change silently.
    """
    X = rng.normal(5.0, 2.0, size=(20, 50))
    Z = SNV().fit_transform(X)
    assert np.allclose(Z.mean(axis=1), 0.0, atol=1e-10)
    assert np.allclose(Z.std(axis=1), 1.0, atol=1e-10)


def test_snv_is_invariant_to_row_affine_transforms():
    """SNV is meant to remove multiplicative and additive scatter."""
    x = rng.normal(size=(1, 60))
    a, b = 3.7, -1.4
    Z1 = SNV().fit_transform(x)
    Z2 = SNV().fit_transform(a * x + b)
    assert np.allclose(Z1, Z2, atol=1e-9)


def test_msc_recovers_a_known_scatter_distortion():
    """A spectrum scaled and offset from the reference must be mapped back."""
    base = np.abs(rng.normal(1.0, 0.2, size=80)) + 1.0
    Xtr = np.tile(base, (10, 1)) + rng.normal(0, 1e-3, size=(10, 80))
    msc = MSC().fit(Xtr)
    distorted = 2.5 * base + 0.8
    out = msc.transform(distorted[None, :])
    assert np.allclose(out[0], base, atol=1e-2)


def test_msc_reference_comes_from_training_rows_only():
    """Leakage control: the MSC reference must not see the test rows."""
    Xtr = rng.normal(size=(12, 40))
    Xte = rng.normal(size=(5, 40)) + 100.0
    msc = MSC().fit(Xtr)
    ref_before = msc.reference_.copy()
    msc.transform(Xte)
    assert np.array_equal(ref_before, msc.reference_)
    assert np.allclose(msc.reference_, Xtr.mean(axis=0))


def test_first_derivative_of_a_ramp_is_constant():
    x = np.arange(100, dtype=float) * 0.5
    D = FirstDerivative().fit_transform(x[None, :])
    assert np.allclose(D[0, 2:-2], D[0, 2], atol=1e-8)


@pytest.mark.parametrize("name", PREPROCESSOR_NAMES)
def test_every_preprocessor_is_finite_and_shape_preserving(name):
    X = np.abs(rng.normal(1.0, 0.3, size=(15, 64))) + 0.5
    T = make_preprocessor(name)
    Z = T.fit_transform(X)
    assert Z.shape[0] == X.shape[0]
    assert np.all(np.isfinite(Z))


@pytest.mark.parametrize("name", PREPROCESSOR_NAMES)
def test_preprocessors_are_deterministic(name):
    X = np.abs(rng.normal(1.0, 0.3, size=(15, 64))) + 0.5
    a = make_preprocessor(name).fit(X).transform(X)
    b = make_preprocessor(name).fit(X).transform(X)
    assert np.array_equal(a, b)

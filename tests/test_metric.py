"""Sanity checks on the scoring metric. Run: PYTHONPATH=src python -m pytest -q"""
import numpy as np

from storm import models as M
from storm import topology as T


def test_persistence_known_example():
    d = T.persistence_0d(np.array([3, 1, 5, 2, 4]))
    assert sorted(map(tuple, d)) == [(1.0, 5.0), (2.0, 5.0)]


def test_wasserstein_identity_and_symmetry():
    a = np.array([[0.1, 0.5], [0.2, 0.9]])
    b = np.array([[0.15, 0.6]])
    assert T.wasserstein1(a, a) == 0
    assert np.isclose(T.wasserstein1(a, b), T.wasserstein1(b, a))


def test_quantile_inversion_recovers_median_and_signed_tails():
    q = np.tile(np.arange(-9, 0, dtype=float), (5, 1))     # deciles -9 .. -1
    assert np.allclose(M.invert_quantiles(q, np.full(5, 0.5)), -5.0)
    assert np.allclose(M.invert_quantiles(q, np.full(5, 0.0)), -10.0)
    assert np.allclose(M.invert_quantiles(q, np.full(5, 1.0)), 0.0)


def test_half_recovery_hour():
    x = np.array([-10, -100, -200, -150, -120, -90, -60.0])
    assert T.half_recovery_hour(x) == 6      # first value >= -100 after the minimum (index 5, 1-based 6)
    assert T.half_recovery_hour(np.array([-10, -200, -190.0])) == 4


def _storm(depth, n=168, tmin=6, tau=40.0):
    h = np.arange(n)
    return np.where(h < tmin, depth * (h + 1) / (tmin + 1), depth * np.exp(-(h - tmin) / tau))


def test_oracle_passes_and_wrong_depth_fails_with_threshold():
    rng = np.random.default_rng(0)
    smooth, eps = 6, 15.0
    truth = _storm(-300.0)
    real = truth + rng.normal(0, 3, 168)
    prefix = rng.normal(0, 3, 5)
    pre = rng.normal(0, 3, 504)
    reps = T.noise_replicates(real, pre, 300, rng)
    fp = T.Fingerprint(real, prefix, smooth, eps)
    floor = np.quantile(T.distances_to(fp, reps, prefix, smooth, eps), 0.90)
    tau = max(0.25 * fp.range, floor)
    oracle = truth + rng.normal(0, 3, (200, 168))
    shallow = _storm(-150.0) + rng.normal(0, 3, (200, 168))
    flat = rng.normal(0, 3, (200, 168))
    share = lambda p: (T.distances_to(fp, p, prefix, smooth, eps) <= tau).mean()
    assert share(oracle) >= 0.5
    assert share(shallow) < 0.2
    assert share(flat) < 0.05

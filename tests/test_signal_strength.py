import numpy as np
import pytest

from look_at_scans import signal_strength


def test_rain_is_left_out():
    reflectivity = np.ma.array([20.0, 50.0])
    correlation = np.ma.array([0.70, 0.99])
    # Only the 20 dBZ echo counts, averaged over two points: 100 / 2 = 50.
    assert signal_strength(reflectivity, correlation) == pytest.approx(10 * np.log10(50))


def test_averages_plain_numbers_not_dbz():
    reflectivity = np.ma.array([10.0, 30.0])
    correlation = np.ma.array([0.5, 0.5])
    # (10 + 1000) / 2 = 505. Averaging dBZ directly would wrongly give 20.
    assert signal_strength(reflectivity, correlation) == pytest.approx(10 * np.log10(505))


def test_empty_air_counts_as_zero():
    reflectivity = np.ma.array([20.0, 0.0], mask=[False, True])
    correlation = np.ma.array([0.5, 0.0], mask=[False, True])
    assert signal_strength(reflectivity, correlation) == pytest.approx(10 * np.log10(50))


def test_no_echo_at_all():
    nothing = np.ma.masked_all(3)
    assert signal_strength(nothing, nothing) == -np.inf

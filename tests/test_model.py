import numpy as np
import pytest

from battery_tte import model as m

S3 = dict(C_N=2.1, P=0.8, R=0.07)  # Galaxy S3 case from the paper


def test_full_charge_close_to_rated_energy():
    t = m.tte(1.0, **S3)
    ideal = S3["C_N"] * m.nominal_voltage() / S3["P"]
    assert 9.7 < t < ideal < 9.975  # internal resistance costs a little time


def test_zero_resistance_is_ideal():
    t = m.tte(1.0, S3["C_N"], S3["P"], R=0.0)
    assert t == pytest.approx(S3["C_N"] * m.nominal_voltage() / S3["P"], rel=1e-4)


def test_capacity_is_linear():
    assert m.tte(1.0, 4.2, 0.8, 0.07) == pytest.approx(2 * m.tte(1.0, **S3))


def test_more_resistance_less_time():
    ts = [m.tte(1.0, 2.1, 0.8, R) for R in (0.5, 1, 2, 3, 4, 5)]
    assert all(a > b for a, b in zip(ts, ts[1:]))
    assert ts[0] == pytest.approx(9.58, abs=0.05)   # paper sweep figure
    assert ts[-1] == pytest.approx(5.05, abs=0.05)


def test_power_sweep_matches_paper():
    assert m.tte(1.0, 10, 0.5, 0.07) == pytest.approx(75, abs=0.5)
    assert m.tte(1.0, 10, 2.4, 0.07) == pytest.approx(15.5, abs=0.2)


def test_gaussian_fit_parameters():
    a, b, c = m.fit_gaussian()
    assert a == pytest.approx(1.01, abs=0.01)
    assert b == pytest.approx(25.06, abs=0.05)
    assert c * np.sqrt(2) == pytest.approx(25.44, abs=0.05)  # value printed in the paper


def test_capacity_factor():
    assert m.capacity_factor(25) == pytest.approx(1.0, abs=0.01)
    assert m.capacity_factor(-20, "data") == pytest.approx(5 / 9)
    assert 0.55 < m.capacity_factor(-20) < 0.6  # ~42% loss; studies report 20-50%


def test_ocv_monotone():
    s = np.linspace(0, 1, 200)
    assert np.all(np.diff(m.v_oc(s)) > 0)

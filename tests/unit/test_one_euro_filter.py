from __future__ import annotations

from neonboard.application.services.one_euro_filter import OneEuroFilter


def test_first_value_passes_through() -> None:
    f = OneEuroFilter()
    assert f.filter(1.0, 0.0) == 1.0


def test_constant_signal_converges_to_value() -> None:
    f = OneEuroFilter(min_cutoff=5.0, beta=0.0)
    last = 0.0
    for i in range(120):
        last = f.filter(2.0, i / 30.0)
    assert abs(last - 2.0) < 1e-3


def test_filter_attenuates_high_frequency_noise() -> None:
    raw = OneEuroFilter(min_cutoff=0.5, beta=0.0)
    deviations: list[float] = []
    for i in range(60):
        sample = 1.0 + (1.0 if i % 2 == 0 else -1.0)
        smoothed = raw.filter(sample, i / 30.0)
        deviations.append(abs(smoothed - 1.0))
    assert deviations[-1] < 0.8


def test_reset_clears_state() -> None:
    f = OneEuroFilter()
    f.filter(5.0, 0.0)
    f.filter(5.0, 0.05)
    f.reset()
    assert f.filter(9.0, 0.0) == 9.0


def test_zero_dt_handled() -> None:
    f = OneEuroFilter()
    f.filter(1.0, 0.0)
    result = f.filter(2.0, 0.0)
    assert isinstance(result, float)

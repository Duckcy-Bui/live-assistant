import pytest

from bench.metrics import elapsed_ms, summarize_ms


def test_same_clock_latency_and_missing_samples():
    assert elapsed_ms(1_000_000_000, 1_123_000_000) == 123
    result = summarize_ms([100, None, 200, 300])
    assert result == dict(unit="ms", n_total=4, n_ok=3, n_missing=1,
                          median=200, p95=300, max=300)


def test_p95_nearest_rank():
    assert summarize_ms(list(range(1, 101)))["p95"] == 95


def test_no_measurement_stays_unknown():
    assert summarize_ms([None])["p95"] is None
    assert summarize_ms([])["max"] is None


@pytest.mark.parametrize("value", [-1, float("inf"), float("nan")])
def test_reject_invalid_latency(value):
    with pytest.raises(ValueError):
        summarize_ms([value])


def test_reject_reverse_clock():
    with pytest.raises(ValueError):
        elapsed_ms(2, 1)

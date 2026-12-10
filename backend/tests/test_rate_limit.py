from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from app.core import rate_limit


@pytest.fixture
def clock(monkeypatch):
    """A fake monotonic clock: tests move time forward by changing clock[0]."""
    now = [1000.0]
    monkeypatch.setattr(rate_limit, "time", SimpleNamespace(monotonic=lambda: now[0]))
    return now


def request_from(ip):
    return SimpleNamespace(client=SimpleNamespace(host=ip))


def test_idle_clients_are_forgotten(clock):
    limiter = rate_limit.RateLimiter(max_calls=2, window_seconds=60)
    for i in range(100):
        limiter(request_from(f"10.0.0.{i}"))

    clock[0] += 61
    limiter(request_from("10.0.1.1"))

    assert list(limiter._hits) == ["10.0.1.1"]


def test_sweep_keeps_clients_still_inside_the_window(clock):
    limiter = rate_limit.RateLimiter(max_calls=2, window_seconds=60)
    limiter(request_from("old"))
    clock[0] += 30
    limiter(request_from("recent"))
    limiter(request_from("recent"))

    clock[0] += 31  # "old" has expired, "recent" has not
    limiter(request_from("new"))

    assert "old" not in limiter._hits
    with pytest.raises(HTTPException) as error:
        limiter(request_from("recent"))
    assert error.value.status_code == 429


def test_blocked_client_stays_blocked_after_a_cleanup(clock):
    limiter = rate_limit.RateLimiter(max_calls=2, window_seconds=60)
    limiter(request_from("idle"))
    clock[0] += 30
    limiter(request_from("busy"))
    limiter(request_from("busy"))

    clock[0] += 31  # this request triggers the cleanup itself
    with pytest.raises(HTTPException) as error:
        limiter(request_from("busy"))

    assert "idle" not in limiter._hits  # the cleanup did run
    assert error.value.status_code == 429
    assert error.value.headers == {"Retry-After": "60"}

    clock[0] += 30  # now the two "busy" hits have expired too
    limiter(request_from("busy"))


def test_cleanup_copes_with_a_limit_of_zero(clock):
    limiter = rate_limit.RateLimiter(max_calls=0, window_seconds=60)
    for _ in range(2):
        with pytest.raises(HTTPException) as error:
            limiter(request_from("anyone"))
        assert error.value.status_code == 429
        clock[0] += 61

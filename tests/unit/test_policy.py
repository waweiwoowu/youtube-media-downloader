"""Tests for resilience.policy.run_with_resilience (3.2/3.6).

The policy is exercised with fake attempts so its ordering/fallback behavior is
verified without any network.
"""

import pytest

from ytmd.errors import ExtractionError, ForbiddenError
from ytmd.resilience.policy import run_with_resilience
from ytmd.resilience.strategies import AttemptParams

BASE = AttemptParams(name="base")
LADDER = [AttemptParams(name="s1"), AttemptParams(name="s2"), AttemptParams(name="s3")]


def test_returns_first_attempt_on_success_without_touching_ladder():
    seen = []

    def attempt(p):
        seen.append(p.name)
        return "ok"

    assert run_with_resilience(BASE, LADDER, attempt) == "ok"
    assert seen == ["base"]


def test_non_403_on_first_attempt_fails_fast():
    seen = []

    def attempt(p):
        seen.append(p.name)
        raise ExtractionError("private video")

    with pytest.raises(ExtractionError):
        run_with_resilience(BASE, LADDER, attempt)
    assert seen == ["base"]  # ladder not tried


def test_walks_ladder_in_order_until_one_succeeds():
    def attempt(p):
        if p.name in ("base", "s1"):
            raise ForbiddenError("403")
        return f"won:{p.name}"

    assert run_with_resilience(BASE, LADDER, attempt) == "won:s2"


def test_tolerates_non_403_failure_within_the_ladder():
    def attempt(p):
        if p.name == "base":
            raise ForbiddenError("403")
        if p.name == "s1":
            raise RuntimeError("browser cookies not available")  # mid-ladder, non-403
        return "ok"

    assert run_with_resilience(BASE, LADDER, attempt) == "ok"


def test_raises_last_error_when_every_step_exhausted():
    def attempt(p):
        raise ForbiddenError(f"403 at {p.name}")

    with pytest.raises(ForbiddenError):
        run_with_resilience(BASE, LADDER, attempt)

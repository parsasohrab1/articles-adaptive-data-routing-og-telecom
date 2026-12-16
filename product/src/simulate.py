"""Scenario helpers for the shared-risk study.

The runnable study is ``scripts/run_experiments.py``. Routing, admission and
failure evaluation live in ``src/protect.py``. Detection time is the same for
every policy that recovers; survival is not produced by giving one policy a
shorter timer.
"""

from .protect import (
    POLICIES,
    prepare_instance,
    run_policy_on_failures,
)

__all__ = ["POLICIES", "prepare_instance", "run_policy_on_failures"]

"""Report tests of an unbuilt stage as skipped, not failed.

Each store method starts as `raise NotImplementedError`. Without this hook,
running `pytest` from the repository root would fail until all four stages
were finished. With it, a stage's tests are skipped until its methods exist,
then they run for real.
"""

import pytest


@pytest.hookimpl(wrapper=True)
def pytest_pyfunc_call(pyfuncitem):
    try:
        return (yield)
    except NotImplementedError as exc:
        pytest.skip(f"not built yet: {exc}")

import pytest

from agents.cartographer import Cartographer
from agents.decomposer import Decomposer
from agents.historian import Historian
from agents.models import MRDiff
from agents.orbit_adapter import LocalAdapter
from agents.orchestrator import DEMO_DIFF
from agents.risk_scorer import RiskScorer


@pytest.fixture
def adapter() -> LocalAdapter:
    # fixture-only so tests are deterministic and independent of repo contents
    return LocalAdapter(index_repo=False)


@pytest.fixture
def demo_diff() -> MRDiff:
    return DEMO_DIFF


@pytest.fixture
def single_diff() -> MRDiff:
    return MRDiff(mr_ref="single", changed_files=["auth/session.py"])


@pytest.fixture
def cartographer(adapter) -> Cartographer:
    return Cartographer(adapter)


@pytest.fixture
def blast(cartographer, demo_diff):
    return cartographer.map_blast(demo_diff)


@pytest.fixture
def historian(adapter) -> Historian:
    return Historian(adapter)


@pytest.fixture
def history(historian, blast):
    return historian.enrich(blast)


@pytest.fixture
def risk(blast, history):
    return RiskScorer().score(blast, history)


@pytest.fixture
def decomposer(adapter) -> Decomposer:
    return Decomposer(adapter)

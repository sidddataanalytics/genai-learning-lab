"""A 'smoke test': the smallest possible check that the project is wired up."""

import rag_lab


def test_package_imports():
    assert rag_lab.__version__ == "0.1.0"

"""CGAM cogeneration plant at its design point against the Ebsilon results
of Witte et al. (2022), doi:10.5281/zenodo.6592257.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cases import CGAMDesign  # noqa: E402

from benchmark_tools import run  # noqa: E402


class Model(CGAMDesign):
    pass


if __name__ == "__main__":
    run(Model, __file__)

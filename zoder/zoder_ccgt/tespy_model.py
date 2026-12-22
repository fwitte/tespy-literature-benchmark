"""Combined cycle with district heating of Zoder et al. (2018),
doi:10.3390/en11102609, base case shown without reference values.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cases import CombinedCycle  # noqa: E402

from benchmark_tools import run  # noqa: E402


class Model(CombinedCycle):
    pass


if __name__ == "__main__":
    run(Model, __file__)

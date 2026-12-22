"""HP-21 plant C1B, serial heat exchanger network.

Jørgensen, Ommen, Elmegaard (2021), Int. J. Refrigeration 129, 301-316,
state points of the appendix figures, COP and intermediate pressures of
Table 3.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cases import HP21Case  # noqa: E402
from hp21 import HP21C1B  # noqa: E402

from benchmark_tools import run  # noqa: E402


class Model(HP21Case):
    title = "C1B: one two-stage unit"
    model_class = HP21C1B
    case = "c1b"


if __name__ == "__main__":
    run(Model, __file__)

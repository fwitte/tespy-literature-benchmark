"""HP-19 configuration 5, Table 3 of Jørgensen, Ommen, Markussen, Elmegaard
(2019), IIR ICR, manuscript 1276.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cases import HP19ConfigCase  # noqa: E402

from benchmark_tools import run  # noqa: E402


class Model(HP19ConfigCase):
    title = "Configuration 5: units B0 + B0"
    case = 5


if __name__ == "__main__":
    run(Model, __file__)

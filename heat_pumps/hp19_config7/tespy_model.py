"""HP-19 configuration 7, Table 3 of Jørgensen, Ommen, Markussen, Elmegaard
(2019), IIR ICR, manuscript 1276.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cases import HP19ConfigCase  # noqa: E402

from benchmark_tools import run  # noqa: E402


class Model(HP19ConfigCase):
    title = "Configuration 7: units A + B0"
    case = 7


if __name__ == "__main__":
    run(Model, __file__)

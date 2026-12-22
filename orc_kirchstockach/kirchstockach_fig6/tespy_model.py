"""Double-stage ORC Kirchstockach: variation of the LHT mass flow, Fig. 6.

Heberle, Jahrfeld, Brüggemann (2015), Proceedings World Geothermal Congress
2015.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cases import KirchstockachFig6  # noqa: E402

from benchmark_tools import run  # noqa: E402


class Model(KirchstockachFig6):
    pass


if __name__ == "__main__":
    run(Model, __file__)

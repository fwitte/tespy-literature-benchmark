"""Double-stage ORC Kirchstockach: operating point of Table 3.

Heberle, Jahrfeld, Brüggemann (2015), Proceedings World Geothermal Congress
2015.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cases import KirchstockachDesign  # noqa: E402

from benchmark_tools import run  # noqa: E402


class Model(KirchstockachDesign):
    pass


if __name__ == "__main__":
    run(Model, __file__)

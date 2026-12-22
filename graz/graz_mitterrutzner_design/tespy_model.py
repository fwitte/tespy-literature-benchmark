"""Graz Cycle: full load of the plant of the part load study.

Mitterrutzner, Sanz, Nord (2022), International Journal of Greenhouse Gas
Control 113, 103521, Table 4.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cases import GrazDesign2022  # noqa: E402

from benchmark_tools import run  # noqa: E402


class Model(GrazDesign2022):
    pass


if __name__ == "__main__":
    run(Model, __file__)

"""Graz Cycle: design point with natural gas and the modified component
efficiencies and losses.

Sanz, Jericha, Luckel, Goettlich, Heitmeir (2005), ASME GT2005-68456,
Tables 1 and 2, Fig. 8.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cases import GrazDesign  # noqa: E402

from benchmark_tools import run  # noqa: E402


class Model(GrazDesign):
    pass


if __name__ == "__main__":
    run(Model, __file__)

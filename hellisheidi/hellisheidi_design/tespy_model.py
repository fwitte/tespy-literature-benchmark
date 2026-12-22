"""Geothermal CHP plant Hellisheidi at its design point against the
supplementary Tables A4 and A6 of Manfrida et al. (2023),
doi:10.1016/j.geothermics.2023.102758.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cases import HellisheidiDesign  # noqa: E402

from benchmark_tools import run  # noqa: E402


class Model(HellisheidiDesign):
    pass


if __name__ == "__main__":
    run(Model, __file__)

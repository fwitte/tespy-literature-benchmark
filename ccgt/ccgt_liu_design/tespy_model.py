"""Combined cycle power plant with triple-pressure reheat HRSG: design.

Liu, Karimi (2018), Chemical Engineering Research and Design 131, 29-40,
Table 1.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cases import CombinedCycleDesign  # noqa: E402

from benchmark_tools import run  # noqa: E402


class Model(CombinedCycleDesign):
    pass


if __name__ == "__main__":
    run(Model, __file__)

"""10 MW sCO2 recompression cycle with optimised low side pressure, 50 degC.

Dyreby (2014), Modeling the Supercritical Carbon Dioxide Brayton Cycle with
Recompression, PhD thesis, University of Wisconsin-Madison, Table 6.2.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cases import DyrebyDesign  # noqa: E402

from benchmark_tools import run  # noqa: E402


class Model(DyrebyDesign):
    title = "Optimised recompression cycle, 50 °C and 100 bar"
    design = "optimal_50"


if __name__ == "__main__":
    run(Model, __file__)

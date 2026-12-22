"""10 MW sCO2 recompression cycle, compressor inlet at 32 degC and 8 MPa.

Dyreby (2014), Modeling the Supercritical Carbon Dioxide Brayton Cycle with
Recompression, PhD thesis, University of Wisconsin-Madison, Table 6.1.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cases import DyrebyDesign  # noqa: E402

from benchmark_tools import run  # noqa: E402


class Model(DyrebyDesign):
    title = "Recompression cycle, 32 °C and 80 bar"
    design = "recompression_32"


if __name__ == "__main__":
    run(Model, __file__)

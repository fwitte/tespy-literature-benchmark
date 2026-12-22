"""10 MW simple recuperated sCO2 cycle, compressor inlet at 50 degC and 9 MPa.

Dyreby (2014), Modeling the Supercritical Carbon Dioxide Brayton Cycle with
Recompression, PhD thesis, University of Wisconsin-Madison, Table 6.1.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cases import DyrebyDesign  # noqa: E402

from benchmark_tools import run  # noqa: E402


class Model(DyrebyDesign):
    title = "Simple cycle, 50 °C and 90 bar"
    design = "simple_50"


if __name__ == "__main__":
    run(Model, __file__)

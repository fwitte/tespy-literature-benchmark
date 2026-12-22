"""Recuperated sCO2 cycle with recuperator bypass for waste heat recovery, design.

Alfani, Binotti, Macchi, Silva, Astolfi (2021), Applied Thermal Engineering
195, 117013, Tables 2, 5 and 6.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cases import SCO2Design  # noqa: E402

from benchmark_tools import run  # noqa: E402


class Model(SCO2Design):
    title = "Design"


if __name__ == "__main__":
    run(Model, __file__)

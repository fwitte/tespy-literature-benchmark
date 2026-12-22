"""Recuperated sCO2 cycle with recuperator bypass, part load with constant inventory (S5).

Alfani, Binotti, Macchi, Silva, Astolfi (2021), Applied Thermal Engineering
195, 117013, Table 10.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cases import SCO2PartLoad  # noqa: E402
from reference_sco2 import INVENTORY_NOTE  # noqa: E402

from benchmark_tools import run  # noqa: E402


class Model(SCO2PartLoad):
    title = "Part load, constant CO2 inventory (S5)"
    strategy = "S5"
    notes = SCO2PartLoad.notes + [INVENTORY_NOTE]


if __name__ == "__main__":
    run(Model, __file__)

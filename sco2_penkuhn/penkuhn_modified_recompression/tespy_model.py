"""sCO2 power cycle with 100 MW net power: modified recompression cycle (d).

Penkuhn and Tsatsaronis (2018), 6th International Symposium - Supercritical
CO2 Power Cycles, Pittsburgh, Tables 4 and 5.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cases import ModifiedRecompressionCycle  # noqa: E402

from benchmark_tools import run  # noqa: E402


class Model(ModifiedRecompressionCycle):
    pass


if __name__ == "__main__":
    run(Model, __file__)

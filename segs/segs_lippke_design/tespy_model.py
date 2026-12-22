"""Power block of a 30 MWe SEGS plant, design at 100 % solar load.

F. Lippke (1995), Simulation of the Part-Load Behavior of a 30 MWe SEGS
Plant, SAND95-1293, Fig. 4 and Table 3.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cases import SEGSDesign  # noqa: E402

from benchmark_tools import run  # noqa: E402


class Model(SEGSDesign):
    pass


if __name__ == "__main__":
    run(Model, __file__)

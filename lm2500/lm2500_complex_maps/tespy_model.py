"""LM2500+ gas turbine, complex model (Fig. 4), design and part load with component maps.

Haglind, Elmegaard (2009), Energy 34, 1484-1492, Table 2, Figs. 5 to 10
(maps) and Figs. 12 to 15.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cases import ComplexComponentMaps  # noqa: E402

from benchmark_tools import run  # noqa: E402


class Model(ComplexComponentMaps):
    pass


if __name__ == "__main__":
    run(Model, __file__)

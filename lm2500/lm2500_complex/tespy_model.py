"""LM2500+ gas turbine, complex model (Fig. 4), design and part load with turbine constants.

Haglind, Elmegaard (2009), Energy 34, 1484-1492, Table 2 and Figs. 12 to 15.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cases import ComplexTurbineConstants  # noqa: E402

from benchmark_tools import run  # noqa: E402


class Model(ComplexTurbineConstants):
    pass


if __name__ == "__main__":
    run(Model, __file__)

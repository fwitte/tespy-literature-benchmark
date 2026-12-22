"""Simple heat pump with pure and zeotropic working fluids for four glides
of the heat source.

Zühlsdorf, Jensen, Cignitti, Madsen, Elmegaard (2017), Proceedings of ECOS
2017, Table 2.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cases import WorkingFluids  # noqa: E402

from benchmark_tools import run  # noqa: E402


class Model(WorkingFluids):
    pass


if __name__ == "__main__":
    run(Model, __file__)

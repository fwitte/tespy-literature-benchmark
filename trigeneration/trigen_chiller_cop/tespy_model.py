"""LiBr-water absorption chiller, COP against the desorber temperature.

Schifflechner et al. (2023), Renewable Energy 207, 218-233, Fig. 4.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cases import ChillerCOPCurve  # noqa: E402

from benchmark_tools import run  # noqa: E402


class Model(ChillerCOPCurve):
    title = "COP curve of the absorption chiller"


if __name__ == "__main__":
    run(Model, __file__)

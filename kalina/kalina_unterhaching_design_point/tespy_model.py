"""Kalina cycle Unterhaching, part load with the design point model of Table 4.

Dawo, Wieland, Spliethoff (2019), Energy 174, 625-637, compared with the
model results of Fig. 8.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cases import KalinaPartLoad  # noqa: E402

from benchmark_tools import run  # noqa: E402


class Model(KalinaPartLoad):
    title = "Design point model"
    variant = "design_point"


if __name__ == "__main__":
    run(Model, __file__)

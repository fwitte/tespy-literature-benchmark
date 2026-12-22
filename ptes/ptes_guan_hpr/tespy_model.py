"""Brayton PTES with molten salt and pressurised water storage, high first-stage discharging
pressure ratio (HPR).

Guan et al. (2026), Applied Thermal Engineering 303, 132397, Table 4.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cases import GuanOperatingPoint  # noqa: E402
from reference_ptes import NOTES  # noqa: E402

from benchmark_tools import run  # noqa: E402


class Model(GuanOperatingPoint):
    title = "High first-stage discharging pressure ratio (HPR)"
    point = "hpr"
    notes = NOTES["hpr"]


if __name__ == "__main__":
    run(Model, __file__)

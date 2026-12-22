"""Brayton PTES with molten salt and pressurised water storage, minimum levelized cost of
storage (MLC).

Guan et al. (2026), Applied Thermal Engineering 303, 132397, Tables 8 and 9.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cases import GuanOperatingPoint  # noqa: E402
from reference_ptes import NOTES  # noqa: E402

from benchmark_tools import run  # noqa: E402


class Model(GuanOperatingPoint):
    title = "Minimum levelized cost of storage (MLC)"
    point = "mlc"
    notes = NOTES["mlc"]


if __name__ == "__main__":
    run(Model, __file__)

"""KCS 11 at the optima of three flue gas inlet temperatures.

Bahrampoury, Behbahaninia (2017), Energy Conversion and Management 152,
110-123, Tables 8 and 9.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cases import KCS11Optima  # noqa: E402

from benchmark_tools import run  # noqa: E402


class Model(KCS11Optima):
    pass


if __name__ == "__main__":
    run(Model, __file__)

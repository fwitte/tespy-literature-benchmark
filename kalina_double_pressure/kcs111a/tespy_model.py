"""Double pressure Kalina cycle KCS 111a at the base condition.

Bahrampoury, Behbahaninia (2017), Energy Conversion and Management 152,
110-123, Tables 5 and 7.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cases import KCS111aBase  # noqa: E402

from benchmark_tools import run  # noqa: E402


class Model(KCS111aBase):
    pass


if __name__ == "__main__":
    run(Model, __file__)

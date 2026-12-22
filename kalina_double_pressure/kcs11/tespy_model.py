"""KCS 11 (Kalina cycle system 11) at the base condition.

Bahrampoury, Behbahaninia (2017), Energy Conversion and Management 152,
110-123, Tables 4 and 7.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cases import KCS11Base  # noqa: E402

from benchmark_tools import run  # noqa: E402


class Model(KCS11Base):
    pass


if __name__ == "__main__":
    run(Model, __file__)

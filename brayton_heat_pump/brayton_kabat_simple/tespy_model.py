"""Reversed Brayton heat pump with air: simple recuperated cycle PA0-R.

Kabat, Jende, Yücel, Stathopoulos (2025), International Journal of
Sustainable Energy 44 (1), 2515452, Tables 6, A2 and A3.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cases import SimpleCycle  # noqa: E402

from benchmark_tools import run  # noqa: E402


class Model(SimpleCycle):
    pass


if __name__ == "__main__":
    run(Model, __file__)

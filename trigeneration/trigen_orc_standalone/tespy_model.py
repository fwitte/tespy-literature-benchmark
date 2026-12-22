"""ORC with R1233zd(E) of the paper without internal heat exchanger.

Schifflechner et al. (2023), Renewable Energy 207, 218-233, Tables A3 and A4.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cases import StandaloneORCValidation  # noqa: E402

from benchmark_tools import run  # noqa: E402


class Model(StandaloneORCValidation):
    title = "ORC of the paper"


if __name__ == "__main__":
    run(Model, __file__)

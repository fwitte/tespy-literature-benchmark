"""ORC with R1233zd(E) and internal heat exchanger of Heberle et al. (2016).

Schifflechner et al. (2023), Renewable Energy 207, 218-233, Tables A3 and A4.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cases import HeberleORCValidation  # noqa: E402

from benchmark_tools import run  # noqa: E402


class Model(HeberleORCValidation):
    title = "ORC of Heberle et al. with internal heat exchanger"


if __name__ == "__main__":
    run(Model, __file__)

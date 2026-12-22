"""HP-18 heat exchanger network (2), Tables 4 and 5 of Jørgensen et al.
(2018), 13th IIR Gustav Lorentzen Conference.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cases import HP18Case  # noqa: E402

from benchmark_tools import run  # noqa: E402


class Model(HP18Case):
    title = "Heat exchanger network 2"
    case = 2


if __name__ == "__main__":
    run(Model, __file__)

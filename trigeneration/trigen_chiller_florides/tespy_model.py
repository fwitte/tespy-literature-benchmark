"""LiBr-water absorption chiller with the inputs of Florides et al. (2003).

Schifflechner et al. (2023), Renewable Energy 207, 218-233, Tables A1 and A2.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cases import ChillerValidation  # noqa: E402

from benchmark_tools import run  # noqa: E402


class Model(ChillerValidation):
    title = "Absorption chiller of Florides et al."


if __name__ == "__main__":
    run(Model, __file__)

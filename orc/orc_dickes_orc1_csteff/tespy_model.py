"""3 kWe ORC test rig in off-design, constant efficiency models.

Dickes, Dumont, Daccord, Quoilin, Lemort (2017), Energy 123, 710-727,
compared with the model results of Fig. 10 and Fig. 12a.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cases import ORC1ConstantEfficiencyCase  # noqa: E402

from benchmark_tools import run  # noqa: E402


class Model(ORC1ConstantEfficiencyCase):
    title = "Constant efficiency models (CstEff)"


if __name__ == "__main__":
    run(Model, __file__)

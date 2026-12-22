"""HP-18 heat exchanger network (2) at the published optimal intermediate temperatures (Table 5)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from optimization import IntermediateTemperatureCase  # noqa: E402

from benchmark_tools import run  # noqa: E402


class Model(IntermediateTemperatureCase):
    title = "Heat exchanger network 2 at the published optimal intermediate temperatures"
    case = 2


if __name__ == "__main__":
    run(Model, __file__)

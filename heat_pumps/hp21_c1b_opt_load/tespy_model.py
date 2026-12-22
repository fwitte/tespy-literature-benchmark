"""HP-21 C1B at the published optimal load share and intermediate pressure (Table 4)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from optimization import LoadShareCase  # noqa: E402

from benchmark_tools import run  # noqa: E402


class Model(LoadShareCase):
    title = "C1B at the optimal intermediate pressure"
    case = "c1b"


if __name__ == "__main__":
    run(Model, __file__)

"""HP-18 pinch target of HENopt at the published optimum (Table 5)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from optimization import HP18TargetCase  # noqa: E402

from benchmark_tools import run  # noqa: E402


class Model(HP18TargetCase):
    title = "Pinch target of the optimized heat exchanger network"
    case = None


if __name__ == "__main__":
    run(Model, __file__)

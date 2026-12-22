"""HP-21 C2B pinch target at the published optimum (Table 5)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from optimization import TargetCase  # noqa: E402

from benchmark_tools import run  # noqa: E402


class Model(TargetCase):
    title = "C2B pinch target at the published optimum"
    case = "c2b"


if __name__ == "__main__":
    run(Model, __file__)

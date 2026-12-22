"""Benchmark cases of the PTES system after Guan et al. (2026)."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE.parent))

from benchmark_tools import Case  # noqa: E402

import ptes  # noqa: E402
import reference_ptes  # noqa: E402


class GuanOperatingPoint(Case):
    """One operating point of Tables 4 and 8: charging and discharging
    cycle with both storages."""

    source = reference_ptes.SOURCE
    tolerances = reference_ptes.TOLERANCES
    point = None
    kinds = {"states": "connection", "heat": "component", "power": "component"}

    def reference_table(self):
        return reference_ptes.reference(self.point)

    def build(self):
        self.model = ptes.create(self.point)
        self.nw = self.model.nw

    def results(self):
        return self.model.results(self.point)

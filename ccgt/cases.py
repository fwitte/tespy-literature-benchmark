"""Benchmark cases of the combined cycle after Liu and Karimi (2018)."""
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE.parent))

from benchmark_tools import Case  # noqa: E402

import reference_ccgt  # noqa: E402
from ccgt import CombinedCycle  # noqa: E402


class CombinedCycleDesign(Case):
    """Design point of Table 1."""

    title = "Combined cycle, design point (Table 1)"
    source = reference_ccgt.SOURCE
    notes = reference_ccgt.NOTES
    tolerances = reference_ccgt.TOLERANCES

    def reference_table(self):
        return reference_ccgt.reference()

    def build(self):
        self.model = CombinedCycle()
        self.nw = self.model.nw

    def results(self):
        values = self.model.performance()
        index = pd.MultiIndex.from_tuples(
            [("design", "plant", quantity) for quantity in values], names=reference_ccgt.INDEX
        )
        return pd.Series(list(values.values()), index=index, name="value")


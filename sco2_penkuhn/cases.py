"""Benchmark cases of the sCO2 cycles after Penkuhn and Tsatsaronis (2018)."""
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE.parent))

from benchmark_tools import Case  # noqa: E402

import reference_penkuhn as reference  # noqa: E402
from sco2_penkuhn import SCO2ModifiedRecompression  # noqa: E402
from sco2_penkuhn import SCO2Recompression  # noqa: E402
from sco2_penkuhn import SCO2Recuperated  # noqa: E402
from sco2_penkuhn import SCO2Reheating  # noqa: E402


class RecuperatedCycle(Case):
    """Cycle (a)."""

    title = "Recuperated cycle (a)"
    source = reference.SOURCE
    notes = reference.NOTES
    tolerances = reference.TOLERANCES
    cycle = "a"
    template = SCO2Recuperated

    def reference_table(self):
        return reference.reference(self.cycle)

    def build(self):
        self.model = self.template()
        self.nw = self.model.nw

    def results(self):
        states = self.model.state_table()
        values = {("streams", name, "T"): states.loc[name, "T"] for name in states.index}
        values[("performance", "cycle", "eta_th")] = self.model.thermal_efficiency()
        index = pd.MultiIndex.from_tuples(list(values), names=reference.INDEX)
        return pd.Series(list(values.values()), index=index, name="value")


class ReheatingCycle(RecuperatedCycle):
    """Cycle (b)."""

    title = "Reheating cycle (b)"
    cycle = "b"
    template = SCO2Reheating


class RecompressionCycle(RecuperatedCycle):
    """Cycle (c)."""

    title = "Recompression cycle (c)"
    cycle = "c"
    template = SCO2Recompression


class ModifiedRecompressionCycle(RecuperatedCycle):
    """Cycle (d)."""

    title = "Modified recompression cycle (d)"
    cycle = "d"
    template = SCO2ModifiedRecompression

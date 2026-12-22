"""Benchmark cases of the reversed Brayton heat pumps after Kabat et al.
(2025)."""
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE.parent))

from benchmark_tools import Case  # noqa: E402

import reference_brayton as reference  # noqa: E402
from brayton import BraytonHeatPump  # noqa: E402
from brayton import BraytonHeatPumpIntercooledReheated  # noqa: E402


class SimpleCycle(Case):
    """Cycle PA0-R."""

    title = "Simple recuperated cycle PA0-R"
    source = reference.SOURCE
    tolerances = reference.TOLERANCES
    cycle = "PA0-R"
    template = BraytonHeatPump
    kinds = {"states": "connection"}

    def reference_table(self):
        return reference.reference(self.cycle)

    @property
    def notes(self):
        return reference.NOTES + reference.CASE_NOTES[self.cycle]

    def build(self):
        self.model = self.template()
        self.nw = self.model.nw

    def results(self):
        states = self.model.state_table()
        values = {
            ("states", name, quantity): states.loc[name, quantity]
            for name in states.index for quantity in ("T", "p", "m")
        }
        values.update({("performance", *key): value for key, value in self.model.performance().items()})
        index = pd.MultiIndex.from_tuples(list(values), names=reference.INDEX)
        return pd.Series(list(values.values()), index=index, name="value")


class IntercooledReheatedCycle(SimpleCycle):
    """Cycle PA3-CCTT-R."""

    title = "Intercooled and reheated cycle PA3-CCTT-R"
    cycle = "PA3-CCTT-R"
    template = BraytonHeatPumpIntercooledReheated

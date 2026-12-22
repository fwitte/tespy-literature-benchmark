"""Benchmark case of the CGAM cogeneration plant."""
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE.parent))

from benchmark_tools import Case  # noqa: E402

import reference_cgam as reference  # noqa: E402
from cgam import CGAM  # noqa: E402


class CGAMDesign(Case):
    """Design point of the CGAM plant."""

    title = "Design point against Ebsilon Professional"
    source = reference.SOURCE
    notes = reference.NOTES
    tolerances = reference.TOLERANCES

    def reference_table(self):
        return reference.reference()

    def build(self):
        self.model = CGAM()
        self.nw = self.model.nw

    def results(self):
        states = self.model.state_table()
        values = {
            ("states", name, quantity): states.loc[name, quantity]
            for name in states.index for quantity in states.columns
        }
        values[("power", "AC", "P")] = self.model.compressor_power()
        index = pd.MultiIndex.from_tuples(list(values), names=reference.INDEX)
        return pd.Series(list(values.values()), index=index, name="value")

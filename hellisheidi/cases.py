"""Benchmark case of the geothermal CHP plant Hellisheidi."""
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE.parent))

from benchmark_tools import Case  # noqa: E402

import reference_hellisheidi as reference  # noqa: E402
from hellisheidi import Hellisheidi  # noqa: E402


class HellisheidiDesign(Case):
    """Operating point of Tables A4 and A6."""

    title = "Design point of Tables A4 and A6"
    source = reference.SOURCE
    notes = reference.NOTES
    tolerances = reference.TOLERANCES

    def reference_table(self):
        return reference.reference()

    def build(self):
        self.model = Hellisheidi()
        self.nw = self.model.nw

    def results(self):
        states = self.model.state_table()
        values = {
            ("states", name, quantity): states.loc[name, quantity]
            for name in states.index for quantity in states.columns
        }
        values.update({("performance", *key): value for key, value in self.model.performance().items()})
        index = pd.MultiIndex.from_tuples(list(values), names=reference.INDEX)
        return pd.Series(list(values.values()), index=index, name="value")

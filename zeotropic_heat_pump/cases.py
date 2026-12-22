"""Benchmark case of the heat pump with pure and zeotropic working fluids
after Zühlsdorf et al. (2017)."""
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE.parent))

from benchmark_tools import Case  # noqa: E402

import reference_zuehlsdorf as reference  # noqa: E402
from heat_pump import HeatPump  # noqa: E402
from heat_pump import mixture  # noqa: E402


class WorkingFluids(Case):
    """The rows of Table 2, one network per row."""

    title = "Pure and zeotropic working fluids (Table 2)"
    source = reference.SOURCE
    notes = reference.NOTES
    tolerances = reference.TOLERANCES
    requires = (reference.BACK_END,)

    def reference_table(self):
        return reference.reference()

    def build(self):
        self.build_row(next(reference.TABLE2.itertuples()))

    def build_row(self, row):
        if len(row.composition) == 1:
            fluid = next(iter(row.composition))
        else:
            fluid = mixture(row.composition, back_end=reference.BACK_END)
        self.model = HeatPump(
            working_fluid=fluid, T_source_out=reference.CASES[row.case], saturated_discharge=row.wet_compression
        )
        self.nw = self.model.nw

    def solve(self):
        values = {}
        for row in reference.TABLE2.itertuples():
            self.build_row(row)
            self.solve_step("design", point=f"case {row.case}, {row.fluid}")
            for quantity, value in self.model.performance().items():
                values[(f"case {row.case}", row.fluid, quantity)] = value
        index = pd.MultiIndex.from_tuples(list(values), names=reference.INDEX)
        self.values = pd.Series(list(values.values()), index=index, name="value")

    def results(self):
        return self.values

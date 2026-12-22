"""Benchmark cases of the double-stage ORC Kirchstockach after Heberle et
al. (2015)."""
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE.parent))

from benchmark_tools import Case  # noqa: E402

import reference_kirchstockach as reference  # noqa: E402
from kirchstockach import Kirchstockach  # noqa: E402


def long_format(table, values):
    """Values by (item, quantity) with the index of the reference table."""
    index = pd.MultiIndex.from_tuples([(table, *key) for key in values], names=reference.INDEX)
    return pd.Series(list(values.values()), index=index, name="value")


class KirchstockachDesign(Case):
    """Operating point of Table 3."""

    title = "Design"
    source = reference.SOURCE
    notes = reference.DESIGN_NOTES
    tolerances = reference.DESIGN_TOLERANCES
    kinds = {"states": "connection"}

    def reference_table(self):
        return reference.reference_design()

    def build(self):
        self.model = Kirchstockach()
        self.nw = self.model.nw

    def results(self):
        states = self.model.state_table()
        values = {(name, quantity): states.loc[name, quantity] for name in states.index for quantity in ("T", "m")}
        performance = {("plant", quantity): value for quantity, value in self.model.performance().items()}
        return pd.concat([long_format("states", values), long_format("performance", performance)])


class KirchstockachFig6(Case):
    """Variation of the LHT mass flow of Fig. 6 from the design."""

    title = "Mass flow variation of the low temperature preheater"
    source = reference.SOURCE
    notes = reference.FIG6_NOTES
    tolerances = reference.FIG6_TOLERANCES
    modes = {"fig6": "offdesign"}

    def reference_table(self):
        return reference.reference_fig6()

    def build(self):
        self.model = Kirchstockach()
        self.nw = self.model.nw

    def solve(self):
        model = self.model
        self.solve_step("design")
        model.fix_design()
        # mass flow at which the pinch of the LHT preheater is reached
        model.gD2.set_attr(m=None)
        model.lht_preheater.set_attr(ttd_u=model.pinch_lht)
        self.solve_step("design", section="offdesign")
        m_switch = model.gD2.m.val
        values = {}
        for flow in reference.FIG6.index:
            model.set_lht_flow(flow, flow > m_switch)
            self.solve_step("design", point=f"m_LHT {flow}", section="offdesign")
            item = f"m_LHT {flow}"
            values[(item, "T_C")] = model.gC.T.val
            values[(item, "T_F")] = model.gF.T.val
            values[(item, "m_LT")] = model.c7.m.val
        self.values = long_format("fig6", values)

    def results(self):
        return self.values

"""Benchmark cases of the ORC after Dickes et al. (2017)."""
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE.parent))

from benchmark_tools import Case  # noqa: E402

import reference_orc  # noqa: E402
from orc import ORC1ConstantEfficiency  # noqa: E402
from orc import ORC1Polynomial  # noqa: E402


class ORC1Case(Case):
    """All 45 measured points of the test rig ORC1 in the order of Table
    A.6, every point starts from the solution of the previous one. The
    results are the thermal efficiency per point and the cycle temperatures
    of the point of Fig. 10."""

    source = reference_orc.SOURCE
    template = None
    kinds = {"efficiency": "network", "state": "connection"}

    def reference_table(self):
        return reference_orc.reference(self.template.family)

    def build(self):
        self.model = self.template()
        self.nw = self.model.nw

    def solve(self):
        self.efficiency = {}
        for point in reference_orc.DATA.index:
            self.model.set_operating_point(point)
            self.solve_step("design", point=f"point {point}")
            self.efficiency[point] = self.model.thermal_efficiency()
            if point == reference_orc.FIG10_POINT:
                self.temperatures = self.model.temperatures()

    def results(self):
        family = self.model.family
        results = pd.Series({
            **{("efficiency", family, f"point {point}", "eta_th"): eta for point, eta in self.efficiency.items()},
            **{("state", family, label, "T"): T for label, T in self.temperatures.items()},
        })
        results.index.names = reference_orc.INDEX
        return results


class ORC1ConstantEfficiencyCase(ORC1Case):
    template = ORC1ConstantEfficiency
    tolerances = reference_orc.TOLERANCES["CstEff"]
    notes = reference_orc.NOTES["CstEff"]


class ORC1PolynomialCase(ORC1Case):
    template = ORC1Polynomial
    tolerances = reference_orc.TOLERANCES["PolEff"]
    notes = reference_orc.NOTES["PolEff"]

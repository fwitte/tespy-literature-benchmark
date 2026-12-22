"""Benchmark cases of the gas turbine and the combined cycle of Zoder et al.
(2018)."""
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE.parent))

from benchmark_tools import Case  # noqa: E402

import reference_zoder as reference  # noqa: E402
from ccgt_zoder import CCGT  # noqa: E402
from gas_turbine import PRESSURE_RATIO  # noqa: E402
from gas_turbine import GasTurbine  # noqa: E402


class GasTurbineMaps(Case):
    """Design point and the characteristic maps of Fig. 6."""

    title = "Open cycle gas turbine, characteristic maps of Fig. 6"
    source = reference.SOURCE
    notes = reference.GT_NOTES
    tolerances = reference.TOLERANCES

    def reference_table(self):
        return reference.reference_gt()

    def build(self):
        self.model = GasTurbine()
        self.nw = self.model.nw

    def solve(self):
        model = self.model
        self.solve_step("design", point="design")
        values = {("design", "SC", "LHV"): model.performance()["LHV"]}
        # every turbine inlet temperature is approached at the design pressure
        # ratio, then the pressure ratios in steps away from it
        for tit in reference.FIG6.index.unique("TIT"):
            pressure_ratios = sorted(reference.FIG6.loc[tit].index, key=lambda pr: abs(pr - PRESSURE_RATIO))
            model.set_operating_point(PRESSURE_RATIO, tit)
            self.solve_step("design")
            for pr in pressure_ratios:
                if (tit, pr) in reference.EXCLUDED_POINTS:
                    continue
                model.set_operating_point(pr, tit)
                self.solve_step("design", point=f"TIT {tit} pr {pr}")
                performance = model.performance()
                for quantity in ("w", "eta", "T_exhaust"):
                    values[("fig6", f"TIT {tit} pr {pr}", quantity)] = performance[quantity]
        index = pd.MultiIndex.from_tuples(list(values), names=reference.INDEX)
        self.values = pd.Series(list(values.values()), index=index, name="value")

    def results(self):
        return self.values


class CombinedCycle(Case):
    """Base case of the combined cycle with district heating, shown without
    reference values."""

    title = "Combined cycle with district heating, without reference values"
    validated = False
    source = reference.SOURCE
    notes = reference.CCGT_NOTES
    tolerances = reference.TOLERANCES

    def reference_table(self):
        return reference.reference_ccgt()

    def build(self):
        self.model = CCGT()
        self.nw = self.model.nw

    def results(self):
        return pd.Series(dtype=float)

    def report_lines(self):
        lines = ["## Results of the base case", "", "| result | value |", "|---|---:|"]
        lines += [f"| {name} | {value:.4g} |" for name, value in self.model.performance().items()]
        return lines + [""]

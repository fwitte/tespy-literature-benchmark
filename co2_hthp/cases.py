"""Benchmark case of the transcritical CO2 high temperature heat pump after
Steinberg et al. (2025)."""
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE.parent))

from benchmark_tools import Case  # noqa: E402

import reference_steinberg as reference  # noqa: E402
from co2_hthp import CO2HeatPump  # noqa: E402
from co2_hthp import CO2HeatPumpBypass  # noqa: E402


class Versions(Case):
    """Three versions with two steam demands, one network per combination."""

    title = "Three versions for two steam demands (Table 2)"
    source = reference.SOURCE
    notes = reference.NOTES
    tolerances = reference.TOLERANCES

    def reference_table(self):
        return reference.reference()

    def build(self):
        self.build_model("LP steam", "version 1")

    def build_model(self, demand, version, **inputs):
        model_class = CO2HeatPump if version == "version 1" else CO2HeatPumpBypass
        self.model = model_class(
            **reference.DEMANDS[demand], **reference.VERSIONS[version], **reference.CALIBRATION, **inputs
        )
        self.nw = self.model.nw

    def solve(self):
        self.values = {}
        for demand, version in reference.TABLE2[["table", "item"]].drop_duplicates().itertuples(index=False):
            if version == "version 1":
                self.build_model(demand, version)
                self.solve_step("design", point=f"{demand}, {version}")
                performance = self.model.performance()
            else:
                performance = self.solve_best_approach(demand, version)
            for quantity, value in performance.items():
                self.values[(demand, version, quantity)] = value

    def solve_best_approach(self, demand, version):
        """Solve all candidates of the temperature difference at the cold end
        of the steam evaporator and return the results with the highest
        COP."""
        first = self.solve_first_approach(demand, version)
        candidates = []
        for approach in sorted(reference.APPROACH, key=lambda approach: abs(approach - first)):
            self.model.sink_hx.set_attr(ttd_l=approach)
            self.solve_step("design")
            candidates.append((self.model.performance(), self.input_snapshots[-1]))
        performance, snapshot = max(candidates, key=lambda candidate: candidate[0]["COP"])
        # show the inputs of the chosen candidate
        snapshot[1] = f"{demand}, {version}"
        return performance

    def solve_first_approach(self, demand, version):
        """Build the network with the first candidate that has a solution
        without a previous one. The other candidates continue from this
        solution, because not all of them converge on their own."""
        for approach in reference.APPROACH:
            self.build_model(demand, version, approach_evaporator=approach)
            try:
                self.solve_step("design")
            except RuntimeError:
                continue
            return approach
        raise RuntimeError(f"no candidate of {demand}, {version} has a solution")

    def results(self):
        index = pd.MultiIndex.from_tuples(list(self.values), names=reference.INDEX)
        return pd.Series(list(self.values.values()), index=index, name="value")

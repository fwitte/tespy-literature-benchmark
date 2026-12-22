"""Benchmark cases of the Graz Cycle after Sanz et al. (2005) and
Mitterrutzner et al. (2022)."""
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE.parent))

from benchmark_tools import Case  # noqa: E402

import reference_graz  # noqa: E402
import reference_part_load  # noqa: E402
from graz import GrazCycle  # noqa: E402
from graz import GrazCycle2022  # noqa: E402


class GrazDesign(Case):
    """Design point of Fig. 8 and Table 2."""

    title = "Design of Sanz et al. (2005)"
    source = reference_graz.SOURCE
    notes = reference_graz.NOTES
    tolerances = reference_graz.TOLERANCES
    kinds = {"stream": "connection"}

    def reference_table(self):
        return reference_graz.reference()

    def build(self):
        self.model = GrazCycle()
        self.nw = self.model.nw

    def solve(self):
        self.model.solve(lambda: self.solve_step("design"))

    def results(self):
        return self.model.results()


class GrazDesign2022(GrazDesign):
    """Full load of the plant of Mitterrutzner et al. (2022), Table 4."""

    title = "Full load of Mitterrutzner et al. (2022)"
    source = reference_part_load.SOURCE
    notes = reference_part_load.DESIGN_NOTES
    tolerances = reference_part_load.TOLERANCES

    def reference_table(self):
        return reference_part_load.reference([100])

    def build(self):
        self.model = GrazCycle2022()
        self.nw = self.model.nw

    def results(self):
        return self.model.key_figures("load 100")


class GrazPartLoad2022(Case):
    """Loads from 90 to 40 % of Table 4 with control strategy S3 (turbine
    inlet temperature of the design, floating pressure of the steam
    generator). The full load is solved first in the same network, the part
    load laws refer to it."""

    title = "Part load of Mitterrutzner et al. (2022), strategy S3"
    source = reference_part_load.SOURCE
    notes = reference_part_load.PART_LOAD_NOTES
    tolerances = reference_part_load.TOLERANCES
    modes = {"part_load": "offdesign"}

    def reference_table(self):
        return reference_part_load.reference(reference_part_load.LOADS[1:])

    def build(self):
        self.model = GrazCycle2022()
        self.nw = self.model.nw

    def solve(self):
        model = self.model
        model.solve(lambda: self.solve_step("design", point="load 100"))
        model.store_design()
        self.points = []
        model.set_part_load_specifications()
        heat_input = reference_part_load.S3["Q_in"][1]
        cooling_ratio = reference_part_load.S3["cooling_ratio"][1]
        for i, load in enumerate(reference_part_load.LOADS[1:], start=1):
            model.set_operating_point(heat_input[i], cooling_ratio[i])
            model.solve_part_load(
                lambda: self.solve_step("design", point=f"load {load}", section="offdesign")
            )
            self.points.append(model.key_figures(f"load {load}"))

    def results(self):
        return pd.concat(self.points)

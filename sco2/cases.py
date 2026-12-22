"""Benchmark cases of the sCO2 cycle after Alfani et al. (2021)."""
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE.parent))

from benchmark_tools import Case  # noqa: E402

import reference_sco2  # noqa: E402
from sco2 import SCO2RecuperatorBypass  # noqa: E402


class SCO2Design(Case):
    """Optimum design of the SRCB configuration."""

    title = "Design"
    source = reference_sco2.SOURCE
    notes = reference_sco2.DESIGN_NOTES
    tolerances = reference_sco2.DESIGN_TOLERANCES
    kinds = {
        **{("design", item): "component" for item in (
            "bhe", "hru", "phe", "recuperator", "compressor", "turbine", "cooling_water_pump"
        )},
        ("design", "bypass"): "connection", ("design", "cooling_water"): "connection",
    }

    def reference_table(self):
        return reference_sco2.design_reference()

    def build(self):
        self.model = SCO2RecuperatorBypass()
        self.nw = self.model.nw

    def results(self):
        return self.model.design_results()


class SCO2PartLoad(SCO2Design):
    """Design, then the four loads of one strategy of Table 10 from 90 to
    30 %, every load starts from the previous solution."""

    strategy = None
    notes = reference_sco2.PART_LOAD_NOTES
    tolerances = reference_sco2.PART_LOAD_TOLERANCES
    modes = {"part_load": "offdesign"}

    def reference_table(self):
        return reference_sco2.part_load_reference(self.strategy)

    def solve(self):
        model = self.model
        self.solve_step("design")
        model.store_design()
        model.set_part_load_specifications()
        self.points = []
        for load in reference_sco2.LOADS:
            model.set_operating_point(self.strategy, load)
            self.solve_step("design", point=f"{self.strategy} {load}", section="offdesign")
            self.points.append(model.part_load_results(f"{self.strategy} {load}"))

    def results(self):
        return pd.concat(self.points)

"""Benchmark cases of the SEGS power block after Lippke (1995)."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE.parent))

from benchmark_tools import Case  # noqa: E402

import reference_segs  # noqa: E402
from segs import SEGSPowerBlock  # noqa: E402


class SEGSDesign(Case):
    """Design case at 100 % solar load (VP4, Fig. 4)."""

    title = "Design case VP4, 100 % solar load"
    source = reference_segs.SOURCE
    notes = reference_segs.DESIGN_NOTES
    tolerances = reference_segs.TOLERANCES
    point = "VP4"
    kinds = {"stream": "connection", "heat_exchanger": "component", "power": "component"}

    def reference_table(self):
        return reference_segs.design_reference()

    def build(self):
        self.model = SEGSPowerBlock()
        self.nw = self.model.nw

    def results(self):
        return self.model.results(self.point)


class SEGSPartLoad(SEGSDesign):
    """Design case VP4, then one part-load heat balance of the report with
    the part-load equations as user defined equations."""

    notes = reference_segs.PART_LOAD_NOTES
    modes = {"stream": "offdesign"}

    def reference_table(self):
        return reference_segs.part_load_reference(self.point)

    def solve(self):
        model = self.model
        self.solve_step("design")
        model.store_design()
        model.set_part_load_specifications()
        model.set_operating_point(self.point)
        self.solve_step("design", point=self.point, section="offdesign")


class SEGSPartLoadVP3(SEGSPartLoad):
    title = "Part load VP3, 31.8 MWe gross"
    point = "VP3"


class SEGSPartLoadVP2(SEGSPartLoad):
    title = "Part load VP2, 23.7 MWe gross"
    notes = reference_segs.PART_LOAD_NOTES + reference_segs.PUMP_NOTES
    point = "VP2"

"""Benchmark cases of the Kalina Unterhaching template: the part-load
model variants of the paper."""
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE.parent))

from benchmark_tools import Case  # noqa: E402

import reference_kalina  # noqa: E402
from kalina import KalinaUnterhaching  # noqa: E402


class KalinaPartLoad(Case):
    """Design at MP, then offdesign at MP and the part-load points 1 to 4
    with the specifications of one model variant of Table 4."""

    source = reference_kalina.SOURCE
    kinds = {"state": "connection", "power": "component"}
    # MP is solved offdesign from the design at MP as well
    modes = {"state": "offdesign", "power": "offdesign"}
    variant = None

    def __init_subclass__(cls):
        # the harness reads notes and tolerances from the class
        cls.notes = reference_kalina.NOTES + [reference_kalina.VARIANT_NOTES[cls.variant]]
        cls.tolerances = reference_kalina.tolerances(cls.variant)

    def build(self):
        self.model = KalinaUnterhaching()
        self.nw = self.model.nw

    def reference_table(self):
        return reference_kalina.variant_reference(self.variant)

    def solve(self):
        model = self.model
        self.solve_step("design")
        model.store_design()
        if self.variant == "design_point":
            model.set_part_load_design_point()
        elif self.variant == "literature":
            model.set_part_load_literature()
        elif self.variant == "model4":
            model.set_part_load_model4()
        else:
            model.set_part_load_model5()
        self.values = {}
        for point in reference_kalina.POINTS:
            model.set_operating_point(point)
            self.solve_step("offdesign", point=point, design_path=model.design)
            self.values.update(model.results(point))

    def results(self):
        return pd.Series(self.values).rename_axis(reference_kalina.INDEX)

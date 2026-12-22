"""Benchmark cases of the LM2500+ gas turbine after Haglind and Elmegaard
(2009)."""
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE.parent))

from benchmark_tools import Case  # noqa: E402

import reference_lm2500 as reference  # noqa: E402
from lm2500 import ComplexGasTurbine  # noqa: E402
from lm2500 import SimpleGasTurbine  # noqa: E402
from lm2500_maps import ComplexGasTurbineMaps  # noqa: E402
from lm2500_maps import SimpleGasTurbineMaps  # noqa: E402


class PartLoad(Case):
    """Design of Table 2, then the loads of Figs. 12 to 15 in descending
    order. Subclasses set :code:`model_class` and :code:`model_name`, the key
    of the reference data."""

    model_class = None
    model_name = None
    part_load_data = None
    source = reference.SOURCE
    modes = {"part_load": "offdesign"}

    def reference_table(self):
        return reference.reference(self.model_name, self.part_load_data)

    def build(self):
        self.model = self.model_class()
        self.nw = self.model.nw

    def solve(self):
        model = self.model
        self.solve_step("design")
        model.store_design()
        values = {("design", "full load", "plant", quantity): value for quantity, value in model.results().items()}
        model.set_part_load_specifications()
        # full load again, now with the part-load equations
        model.set_load(100)
        self.solve_step("offdesign", point="load 100", design_path=model.design)
        loads = [row[0] for row in self.part_load_data[self.model_name]]
        for load in sorted(loads, reverse=True):
            model.set_load(load)
            self.solve_step("offdesign", point=f"load {load}", design_path=model.design)
            for quantity, value in model.results().items():
                values[("part_load", f"load {load}", "plant", quantity)] = value
        index = pd.MultiIndex.from_tuples(list(values), names=reference.INDEX)
        self.values = pd.Series(list(values.values()), index=index, name="value")

    def results(self):
        return self.values


class SimpleTurbineConstants(PartLoad):
    title = "Simple model with turbine constants"
    model_class = SimpleGasTurbine
    model_name = "simple"
    part_load_data = reference.PART_LOAD
    tolerances = reference.SIMPLE_TOLERANCES
    notes = [reference.COMMON_NOTE] + reference.SIMPLE_NOTES


class ComplexTurbineConstants(PartLoad):
    title = "Complex model with turbine constants"
    model_class = ComplexGasTurbine
    model_name = "complex"
    part_load_data = reference.PART_LOAD
    tolerances = reference.COMPLEX_TOLERANCES
    notes = [reference.COMMON_NOTE] + reference.COMPLEX_NOTES


class SimpleComponentMaps(PartLoad):
    title = "Simple model with component maps"
    model_class = SimpleGasTurbineMaps
    model_name = "simple"
    part_load_data = reference.MAP_PART_LOAD
    tolerances = reference.SIMPLE_TOLERANCES
    notes = [reference.COMMON_NOTE, reference.SIMPLE_MAP_NOTE] + reference.MAP_NOTES


class ComplexComponentMaps(PartLoad):
    title = "Complex model with component maps"
    model_class = ComplexGasTurbineMaps
    model_name = "complex"
    part_load_data = reference.MAP_PART_LOAD
    tolerances = reference.COMPLEX_TOLERANCES
    notes = [reference.COMMON_NOTE] + reference.MAP_NOTES

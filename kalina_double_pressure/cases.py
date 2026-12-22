"""Benchmark cases of the double pressure Kalina cycles after Bahrampoury
and Behbahaninia (2017)."""
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE.parent))

from benchmark_tools import Case  # noqa: E402

import reference_double_pressure as reference  # noqa: E402
from double_pressure import KCS11  # noqa: E402
from double_pressure import KCS111a  # noqa: E402
from double_pressure import KCS112a  # noqa: E402
from double_pressure import KCS112b  # noqa: E402


def model_results(model, cycle, point):
    """State table and performance of a solved model in the long format of
    the reference."""
    values = {}
    states = model.state_table()
    for state in states.index:
        for quantity in ("T", "xi", "p", "m"):
            values[("state", point, state, quantity)] = states.loc[state, quantity]
    for quantity, value in model.performance().items():
        values[("performance", point, cycle, quantity)] = value
    index = pd.MultiIndex.from_tuples(list(values), names=reference.INDEX)
    return pd.Series(list(values.values()), index=index, name="value")


class BaseCondition(Case):
    """Cycle at the base condition of Table 3."""

    source = reference.SOURCE
    tolerances = reference.BASE_TOLERANCES
    kinds = {"state": "connection", "performance": "network"}
    cycle = None
    template = None

    def __init_subclass__(cls):
        # the harness reads the notes from the class
        if cls.cycle is not None:
            cls.notes = reference.BASE_NOTES[cls.cycle]

    def reference_table(self):
        return reference.base_reference(self.cycle)

    def build(self):
        self.model = self.template()
        self.nw = self.model.nw

    def results(self):
        return model_results(self.model, self.cycle, reference.BASE_POINT)


class KCS11Base(BaseCondition):
    title = "KCS 11 at the base condition"
    cycle = "KCS11"
    template = KCS11


class KCS111aBase(BaseCondition):
    title = "KCS 111a at the base condition"
    cycle = "KCS111a"
    template = KCS111a


class KCS112aBase(BaseCondition):
    title = "KCS 112a at the base condition"
    cycle = "KCS112a"
    template = KCS112a


class KCS112bBase(BaseCondition):
    title = "KCS 112b at the base condition"
    cycle = "KCS112b"
    template = KCS112b


class KCS11Optima(Case):
    """KCS 11 at the optima of Table 8 for the three flue gas inlet
    temperatures."""

    title = "KCS 11 at the optima"
    source = reference.SOURCE
    tolerances = reference.OPTIMUM_TOLERANCES
    notes = reference.OPTIMUM_NOTES
    kinds = {"performance": "network"}
    cycle = "KCS11"

    def reference_table(self):
        return reference.optimum_reference(self.cycle)

    def build(self):
        self.models = {}
        for point, inputs in reference.OPTIMUM_INPUTS.items():
            x, m, p, _, _ = inputs[self.cycle]
            model = KCS11(T_flue=float(point), x_basic=x, m_basic=m, p_medium=p)
            model.set_internal_pinch()
            self.models[point] = model

    def solve(self):
        for point, model in self.models.items():
            self.nw = model.nw
            self.solve_step("design", point=f"T flue {point} K")

    def results(self):
        return pd.concat([
            model_results(model, self.cycle, point) for point, model in self.models.items()
        ])

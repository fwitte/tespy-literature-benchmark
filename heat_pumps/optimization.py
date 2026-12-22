"""Optimum cases of the ammonia heat pump papers on the templates: the plant
is solved at the optimum the paper publishes, and the results at this point
are compared. The optimization itself is not repeated, it would test the
optimization algorithm rather than the model (the COP is flat around the
optimum, so the location found depends on the algorithm).

- :py:class:`LoadShareCase`: HP-21 Table 4, serial heat exchanger network with
  the published load shares and intermediate pressures.
- :py:class:`TargetCase`: HP-21 Table 5, pinch target with the published
  key temperatures, load shares and intermediate pressures.
- :py:class:`IntermediateTemperatureCase`: HP-18 Table 5, one HEN with the
  published intermediate saturation temperatures of both units.
- :py:class:`HP18TargetCase`: HP-18 HENopt pinch target.

The published decision variables are template parameters (e.g.
"load share 1", "p_int 2", "T_cond 1"). The pinch targets first solve the
plant with its serial heat exchanger network, because they take the
specifications the paper does not publish from this solution.
"""
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE.parent))

from benchmark_tools import Case  # noqa: E402

import hp18  # noqa: E402
import hp21  # noqa: E402
import reference_hp18  # noqa: E402
import reference_optimization  # noqa: E402
import targets  # noqa: E402
from fluids import p_sat  # noqa: E402
from tables import to_long  # noqa: E402


class OptimumCase(Case):
    """Solve at the published optimum.

    Subclasses implement :code:`new_model` (a template with its fixed
    specifications), :code:`optimum_parameters` and
    :code:`optimum_results`.
    """

    tolerances = reference_optimization.TOLERANCES

    def build(self):
        self.model = self.new_model()
        self.nw = self.model.nw

    def solve(self):
        self.parameters = self.optimum_parameters()
        self.model.set_parameters(**self.parameters)
        self.solve_step("design")

    def results(self):
        return to_long({"optimum": self.optimum_results()})


# -- HP-21 Table 4 -----------------------------------------------------------

class LoadShareCase(OptimumCase):
    """Serial heat exchanger network with the published load shares and intermediate
    pressures."""

    source = reference_optimization.SOURCE_HP21

    @property
    def notes(self):
        return reference_optimization.LOAD_NOTES + reference_optimization.LOAD_CASE_NOTES.get(self.case, [])

    @property
    def model_class(self):
        return getattr(hp21, f"HP21{self.case.upper()}")

    def reference_table(self):
        return reference_optimization.load_reference(self.case)

    def new_model(self):
        return self.model_class()

    def optimum_parameters(self):
        units = reference_optimization.LOAD_UNITS.loc[self.case]
        kinds = self.model.units
        parameters = {f"load share {unit}": units.loc[unit, "f_q"] for unit in range(1, len(kinds))}
        parameters.update({
            f"p_int {unit}": units.loc[unit, "p_int"] for unit, kind in enumerate(kinds, start=1) if kind != "A"
        })
        return parameters

    def optimum_results(self):
        return pd.DataFrame([{"unit": 0, "item": "plant", "COP": self.model.cop()}]).set_index(["unit", "item"])


# -- HP-21 Table 5 -----------------------------------------------------------

class TargetCase(OptimumCase):
    """Pinch target at the published key temperatures, load shares and
    intermediate pressures."""

    source = reference_optimization.SOURCE_HP21
    notes = reference_optimization.TARGET_NOTES

    def reference_table(self):
        return reference_optimization.target_reference(self.case)

    def plant(self):
        """Plant with its heat exchanger network, solved before the target."""
        return getattr(hp21, f"HP21{self.case.upper()}")()

    def target(self):
        return getattr(targets, f"HP21Target{self.case.upper()}")()

    def new_model(self):
        serial = self.plant()
        self.solve_step("design", nw=serial.nw)
        model = self.target()
        model.start_from(serial)
        return model

    def optimum_parameters(self):
        units = reference_optimization.TARGET_UNITS.loc[self.case]
        kinds = self.model.units
        parameters = {}
        for unit, kind in enumerate(kinds, start=1):
            parameters[f"T_cond {unit}"] = units.loc[unit, "T_cond"]
            parameters[f"T_sc_out {unit}"] = units.loc[unit, "T_sc_out"]
            if kind == "B":
                parameters[f"T_dshl_out {unit}"] = units.loc[unit, "T_dshl_out"]
                parameters[f"p_int {unit}"] = units.loc[unit, "p_int"]
        parameters.update({f"load share {unit}": units.loc[unit, "f_q"] for unit in range(1, len(kinds))})
        return parameters

    def optimum_results(self):
        return self.model.result_tables()["optimum"].loc[[(0, "plant")], ["COP", "dT_min"]]


# -- HP-18 -------------------------------------------------------------------

class IntermediateTemperatureCase(OptimumCase):
    """HP-18: one heat exchanger network with the published intermediate saturation
    temperatures of both units."""

    source = reference_optimization.SOURCE_HP18
    notes = reference_optimization.HP18_NOTES

    def reference_table(self):
        return reference_optimization.hp18_reference(self.case)

    def new_model(self):
        model = getattr(hp18, f"HP18HEN{self.case}")()
        model.set_parameters(T_m=(None, None))
        return model

    def optimum_parameters(self):
        T_m = reference_hp18.TABLE5_UNITS.loc[self.case, "T_m"]
        return {f"T_m {unit}": T_m.loc[unit] for unit in (1, 2)}

    def optimum_results(self):
        rows = [{"unit": 0, "item": "plant", "COP": self.model.cop()}]
        return pd.DataFrame(rows).set_index(["unit", "item"])


class HP18TargetCase(TargetCase):
    """HP-18 pinch target (COP_opt of the optimized network HENopt) at the
    published condensation and subcooler outlet temperatures and
    intermediate saturation temperatures, load share fixed at 45/55 %, oil
    coolers as hot streams, 3 K pinch. The outlet temperature of the
    low-stage desuperheater is not published and stays at the value of the
    HEN (1) solution."""

    source = reference_optimization.SOURCE_HP18
    notes = reference_optimization.HP18_TARGET_NOTES

    def reference_table(self):
        return reference_optimization.hp18_target_reference()

    def plant(self):
        plant = hp18.HP18HEN1()
        plant.set_parameters(T_m=tuple(reference_hp18.TABLE5_UNITS.loc[1, "T_m"]))
        return plant

    def target(self):
        return targets.HP18Target()

    def optimum_parameters(self):
        units = reference_optimization.HP18_TARGET_UNITS
        parameters = {}
        for unit in (1, 2):
            parameters[f"T_cond {unit}"] = units.loc[unit, "T_cond"]
            parameters[f"T_sc_out {unit}"] = units.loc[unit, "T_sc_out"]
            parameters[f"p_int {unit}"] = p_sat(units.loc[unit, "T_m"])
        return parameters

    def optimum_results(self):
        table = self.model.result_tables()["optimum"]
        return table[["COP", "dT_min", "T_lp_dis", "T_hp_dis", "W_low", "W_high"]]

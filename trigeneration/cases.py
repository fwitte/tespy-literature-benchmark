"""Validation cases of the ORC and the absorption chiller of the geothermal
trigeneration plants of Schifflechner et al. (2023)."""
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE.parent))

from benchmark_tools import Case  # noqa: E402

import reference_trigeneration as reference  # noqa: E402
from chiller import AbsorptionChiller  # noqa: E402
from orc import HeberleORC  # noqa: E402
from orc import StandaloneORC  # noqa: E402


class _TrigenerationCase(Case):
    source = reference.SOURCE
    tolerances = reference.TOLERANCES
    kinds = {
        **{(table, item): "component" for table in ("paper", "Florides", "Heberle") for item in (
            "Q_absorber", "Q_condenser", "Q_evaporator", "W_pump", "P_turbine"
        )},
        **{(table, "T_reinjection"): "connection" for table in ("paper", "Heberle")},
    }


class ChillerValidation(_TrigenerationCase):
    """Chiller with the inputs of Florides et al. (Table A1)."""

    notes = reference.NOTES_CHILLER_VALIDATION

    def reference_table(self):
        return reference.reference_chiller_validation()

    def build(self):
        data = reference.CHILLER_VALIDATION_INPUTS
        self.model = AbsorptionChiller()
        self.nw = self.model.nw
        chiller = self.model.chiller

        # the vapor leaves the desorber with a given temperature
        chiller.desorber.set_attr(vapor_state="free")
        chiller.refrigerant_3.set_attr(T=data["T_vapor"])
        # the condensate is slightly subcooled with the properties used here
        chiller.refrigerant_4.set_attr(x=None, T=data["T_condensate"], p=data["p_high"])
        # the desorber heat is given instead of the evaporator heat
        chiller.evaporator.set_attr(Q=None)
        self.model.set_parameters(**{
            "T absorber": data["T_absorber"], "T desorber": data["T_desorber"], "T evaporator": data["T_evaporator"],
            "eta SHEX": data["eta_SHEX"], "eta RHEX": data["eta_RHEX"], "Q desorber": data["Q_desorber"],
        })

    def results(self):
        values = self.model.chiller.results()
        return pd.Series({
            (column, "validation", quantity, quantity[0]): value
            for column in ("Florides", "paper") for quantity, value in values.items()
        })


class ChillerCOPCurve(_TrigenerationCase):
    """COP against the desorber temperature (Fig. 4)."""

    notes = reference.NOTES_COP_CURVE

    def reference_table(self):
        return reference.reference_cop_curve()

    def build(self):
        self.model = AbsorptionChiller()
        self.nw = self.model.nw

    def solve(self):
        self.cop = {}
        for T in reference.COP_CURVE.index:
            self.model.set_parameters(**{"T desorber": T})
            self.solve_step("design", point=f"T desorber {T:g} degC")
            self.cop[T] = self.model.chiller.cop()

    def results(self):
        return pd.Series({("Fig. 4", "cop", f"{T:g} degC", "COP"): value for T, value in self.cop.items()})


class ORCValidation(_TrigenerationCase):
    """ORC with the inputs of Table A3 at the evaporation pressure of the
    highest turbine power."""

    template = None
    # column of Table A4
    column = None

    def reference_table(self):
        return reference.reference_orc(self.column)

    def build(self):
        self.model = self.template()
        self.nw = self.model.nw

    def solve(self):
        self.model.maximise_turbine_power(lambda: self.solve_step("design"))

    def results(self):
        return pd.Series({
            (self.column, "validation", quantity, quantity[0]): value
            for quantity, value in self.model.results().items()
        })


class StandaloneORCValidation(ORCValidation):
    template = StandaloneORC
    column = "paper"
    notes = reference.NOTES_ORC_STANDALONE


class HeberleORCValidation(ORCValidation):
    template = HeberleORC
    column = "Heberle"
    notes = reference.NOTES_ORC_HEBERLE

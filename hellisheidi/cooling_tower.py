"""Wet cooling tower: the cooling water gives heat and the evaporated water
to a humid air stream.

Ports: cooling water in1 -> out1 (:code:`Connection`), humid air in2 -> out2
(:code:`HAConnection`, mass flow of dry air).

Equations:

- dry air mass flow and air pressure equal at both air ports,
- composition of the cooling water equal at both water ports,
- water balance: water lost by the cooling water = dry air mass flow times
  the rise of its water content,
- energy balance of both streams.

The pressure of the cooling water outlet is not related to the inlet, it is
specified on the connection.
"""
from tespy.components.component import Component
from tespy.tools.data_containers import MandatoryConstraint
from tespy.tools.fluid_properties.mixtures import _get_fluid_alias
from tespy.tools.fluid_properties.mixtures import w_mix_fluid_data


class WetCoolingTower(Component):
    """Wet cooling tower with evaporation into the air."""

    @staticmethod
    def inlets():
        return ["in1", "in2"]

    @staticmethod
    def outlets():
        return ["out1", "out2"]

    def get_mandatory_constraints(self):
        return {
            "air_mass_flow_constraints": MandatoryConstraint(**{
                "structure_matrix": self.air_structure_matrix,
                "num_eq_sets": 1,
                "func_params": {"variable": "m"},
                "description": "dry air mass flow equality constraint",
            }),
            "air_pressure_constraints": MandatoryConstraint(**{
                "structure_matrix": self.air_structure_matrix,
                "num_eq_sets": 1,
                "func_params": {"variable": "p"},
                "description": "air pressure equality constraint",
            }),
            "water_fluid_constraints": MandatoryConstraint(**{
                "structure_matrix": self.water_fluid_structure_matrix,
                "num_eq_sets": 1,
                "description": "cooling water composition equality constraint",
            }),
            "water_balance_constraints": MandatoryConstraint(**{
                "func": self.water_balance_func,
                "dependents": self.water_balance_dependents,
                "num_eq_sets": 1,
                "description": "water balance constraint",
            }),
            "energy_balance_constraints": MandatoryConstraint(**{
                "func": self.energy_balance_func,
                "dependents": self.energy_balance_dependents,
                "num_eq_sets": 1,
                "infer_composition": False,
                "description": "energy balance constraint",
            }),
        }

    def air_structure_matrix(self, k, variable):
        self._structure_matrix[k, self.inl[1].get_attr(variable).sm_col] = 1
        self._structure_matrix[k, self.outl[1].get_attr(variable).sm_col] = -1

    def water_fluid_structure_matrix(self, k):
        self._structure_matrix[k, self.inl[0].fluid.sm_col] = 1
        self._structure_matrix[k, self.outl[0].fluid.sm_col] = -1

    def water_balance_func(self):
        water_in, air_in = self.inl
        water_out, air_out = self.outl
        evaporated = air_in.m.val_SI * (w_mix_fluid_data(air_out.fluid_data) - w_mix_fluid_data(air_in.fluid_data))
        return water_in.m.val_SI - water_out.m.val_SI - evaporated

    def water_balance_dependents(self):
        air_in, air_out = self.inl[1], self.outl[1]
        return {
            "scalars": [self.inl[0].m, self.outl[0].m, air_in.m],
            "vectors": [{
                c.fluid: (
                    _get_fluid_alias("water", c.fluid_data) | _get_fluid_alias("air", c.fluid_data)
                ) & c.fluid.is_var
                for c in (air_in, air_out)
            }],
        }

    def energy_balance_func(self):
        return sum(i.m.val_SI * i.h.val_SI for i in self.inl) - sum(o.m.val_SI * o.h.val_SI for o in self.outl)

    def energy_balance_dependents(self):
        return [var for c in self.inl + self.outl for var in (c.m, c.h)]

    def _initial_composition(self, outlet):
        if outlet is self.outl[1]:
            return dict(self.inl[1].fluid.val)
        return None

    def calc_parameters(self):
        pass

"""Shared base of the ammonia heat pump templates (HP-21, HP-19, HP-18).

A plant template lists its units in :code:`_create_network` (one unit block
of its paper module per unit, :code:`self.hp1`, :code:`self.hp2`, ...) and
writes out the connections between them: heat source, district heating
water and power. The base class holds what all plants share: the template
parameters and the result tables.

It works on tables. Those of the refrigerant cycles are collected from the
units in :code:`unit_blocks` (unit number -> unit block, see
:py:class:`blocks.Unit`):

- :code:`states`: (unit, state) -> refrigerant connection,
- :code:`intermediate`: unit -> intercooler inlet (two-stage units),
- :code:`intermediate_pressure`: unit -> intermediate pressure equation,
- :code:`low_stage_desuperheaters`: unit -> (DSH,L, its refrigerant outlet),
- :code:`compressor_stages`: (unit, stage) -> compressor block,
- :code:`sink_side`: (unit, name) -> heat exchanger to the water,
- :code:`hot_streams`: unit -> list of (heat exchanger, hot inlet, hot
  outlet).

The plant sets the tables of its secondary streams:

- :code:`water`: (unit, heat exchanger) -> water connection after it (only
  where these temperatures are compared),
- :code:`source_out`: unit -> source connection after its evaporator,
- :code:`unit_boundaries`: unit -> water connection after the last heat
  exchanger of the unit, for all units but the last (serial water network,
  load shares as enthalpy specifications).

Class attributes: :code:`units` (type of each unit), :code:`Q_SINK` in kW,
:code:`P_WATER` in bar, :code:`load_share` per unit and
:code:`source_arrangement` ("series": the source passes all evaporators from
the last unit to the first, "parallel": one branch per evaporator).
"""
import pandas as pd

from tespy.models.template import ModelTemplate
from tespy.networks import Network

from fluids import h_water
from tables import to_long


class AmmoniaHeatPumpPlant(ModelTemplate):
    """Results and boundary conditions of a plant."""

    Q_SINK = None
    P_WATER = 5.0
    load_share = ()
    source_arrangement = "series"

    def _parameter_lookup(self):
        lookup = {
            "T sink": {"get": lambda: self.T_sink, "set": self.set_sink_temperatures},
            "T source": {"get": lambda: self.T_source, "set": self.set_source_temperatures},
            "COP": {"get": self.cop},
        }
        for unit, kind in enumerate(self.units, start=1):
            if kind != "A":
                lookup[f"p_int {unit}"] = {
                    "get": lambda unit=unit: self.intermediate[unit].p.val,
                    "set": lambda value, unit=unit: self.set_intermediate_pressure(unit, value),
                }
        return lookup

    def set_intermediate_pressure(self, unit, p):
        """Intermediate pressure of a unit in bar, None for the geometric
        mean of evaporation and condensation pressure."""
        self.intermediate_pressure[unit].params["p_fixed"] = None if p is None else p * 1e5

    def _network(self):
        nw = Network(iterinfo=False)
        nw.units.set_defaults(
            temperature="degC", pressure="bar", enthalpy="kJ/kg",
            pressure_difference="bar", heat="kW", power="kW"
        )
        return nw

    # -- tables of the units --------------------------------------------------

    @property
    def states(self):
        return {
            (number, state): conn
            for number, unit in self.unit_blocks.items() for state, conn in unit.states.items()
        }

    @property
    def intermediate(self):
        return {
            number: unit.intermediate
            for number, unit in self.unit_blocks.items() if unit.intermediate is not None
        }

    @property
    def intermediate_pressure(self):
        return {
            number: unit.intermediate_pressure
            for number, unit in self.unit_blocks.items() if unit.intermediate_pressure is not None
        }

    @property
    def low_stage_desuperheaters(self):
        return {
            number: unit.low_stage_desuperheater
            for number, unit in self.unit_blocks.items() if unit.low_stage_desuperheater is not None
        }

    @property
    def compressor_stages(self):
        return {
            (number, stage): compressor
            for number, unit in self.unit_blocks.items() for stage, compressor in unit.compressor_stages.items()
        }

    @property
    def sink_side(self):
        return {
            (number, name): heat_exchanger
            for number, unit in self.unit_blocks.items() for name, heat_exchanger in unit.sink_side.items()
        }

    @property
    def hot_streams(self):
        return {number: unit.hot_streams for number, unit in self.unit_blocks.items()}

    # -- boundary conditions --------------------------------------------------

    def sink_mass_flow(self, T_in, T_out):
        return self.Q_SINK / (h_water(T_out, self.P_WATER) - h_water(T_in, self.P_WATER))

    def set_sink_temperatures(self, temperatures):
        """Water inlet and outlet temperature; the water mass flow and the
        water enthalpy between the units (load shares) follow."""
        T_in, T_out = temperatures
        self.T_sink = (T_in, T_out)
        h_in, h_out = h_water(T_in, self.P_WATER), h_water(T_out, self.P_WATER)
        self.w_in.set_attr(T=T_in, m=self.sink_mass_flow(T_in, T_out))
        self.w_out.set_attr(T=T_out)
        share = 0.0
        for unit, conn in self.unit_boundaries.items():
            share += self.load_share[unit - 1]
            conn.set_attr(h=h_in + share * (h_out - h_in))

    def set_source_temperatures(self, temperatures):
        T_in, T_out = temperatures
        self.T_source = (T_in, T_out)
        self.src_in.set_attr(T=T_in)
        if self.source_arrangement == "series":
            self.src_out.set_attr(T=T_out)
        else:
            for conn in self.source_out.values():
                conn.set_attr(T=T_out)

    def set_load_shares(self, shares):
        """Load shares of all units (serial water network)."""
        self.load_share = tuple(shares)
        self.set_sink_temperatures(self.T_sink)

    def unit_water_temperatures(self, unit):
        """Estimate of the water inlet and outlet temperature of a unit from
        the load shares, for the choice of specifications."""
        T_in, T_out = self.T_sink
        before = sum(self.load_share[:unit - 1])
        return (
            T_in + before * (T_out - T_in),
            T_in + (before + self.load_share[unit - 1]) * (T_out - T_in),
        )

    # -- results --------------------------------------------------------------

    def cop(self):
        return self.Q_SINK / self.e_grid.E.val

    def refrigerant_states(self):
        rows = [
            (unit, state, c.T.val, c.p.val, c.x.val)
            for (unit, state), c in self.states.items()
        ]
        return pd.DataFrame(rows, columns=["unit", "state", "T", "p", "x"]).set_index(["unit", "state"])

    def water_temperatures(self):
        rows = [(unit, hx, c.T.val) for (unit, hx), c in self.water.items()]
        return pd.DataFrame(rows, columns=["unit", "heat_exchanger", "T"]).set_index(["unit", "heat_exchanger"])

    def source_temperatures(self):
        rows = [(unit, "outlet", c.T.val) for unit, c in self.source_out.items()]
        return pd.DataFrame(rows, columns=["unit", "item", "T"]).set_index(["unit", "item"])

    def intermediate_saturation_temperature(self, unit):
        return self.intermediate[unit].calc_T_dew() - 273.15

    def results(self):
        return to_long(self.result_tables())

    def result_tables(self):
        raise NotImplementedError


def load_share_func(ude):
    """Heat from the hot streams (pairs of inlet and outlet in conns) minus
    the duty Q in W."""
    pairs = zip(ude.conns[::2], ude.conns[1::2])
    return sum(c_in.m.val_SI * (c_in.h.val_SI - c_out.h.val_SI) for c_in, c_out in pairs) - ude.params["Q"]


def load_share_dependents(ude):
    pairs = zip(ude.conns[::2], ude.conns[1::2])
    return [var for c_in, c_out in pairs for var in (c_in.m, c_in.h, c_out.h)]

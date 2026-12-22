"""Pinch targets of the ammonia heat pump plants (HP-21 Table 5, HP-18
HENopt).

A target template is the plant template with the sink side heat exchangers
replaced by heat sinks (:code:`SimpleHeatExchanger`): there is no water
network, every unit delivers its share of the heat, and the key
temperatures (condensation, subcooler outlet, low-stage desuperheater
outlet) and the intermediate pressures are parameters. A design is feasible
if the hot composite curve of all refrigerant and oil streams stays the
minimum temperature difference of the paper (2.5 K in HP-21, 3 K in HP-18)
above the cold composite curve of the district heating water. This
difference is a result of the model, parameter "dT_min".

The key temperatures have no default: start a target from a solved plant
with :py:meth:`PinchTarget.start_from`, which copies its key temperatures,
intermediate pressures and load shares as the initial specification.
"""
import numpy as np
import pandas as pd
from CoolProp.CoolProp import PropsSI

from tespy.components import SimpleHeatExchanger
from tespy.tools import UserDefinedEquation
from tespy.tools.fluid_properties import T_mix_ph

from fluids import WATER
from hp18 import HP18HEN1
from hp21 import HP21C1B
from hp21 import HP21C2A
from hp21 import HP21C2B
from hp21 import HP21C3A
from hp21 import HP21C3B
from plant import load_share_dependents
from plant import load_share_func

# points of the heat axis at which the composite curves are compared
N_GRID = 400


class PinchTarget:
    """Mixin turning a plant template into its pinch target."""

    sink_heat_exchanger = SimpleHeatExchanger

    def _parameter_lookup(self):
        lookup = super()._parameter_lookup()
        for unit, kind in enumerate(self.units, start=1):
            lookup[f"T_cond {unit}"] = {
                "get": lambda unit=unit: self.states[(unit, "cond_in")].T.val,
                "set": lambda value, unit=unit: self.states[(unit, "cond_in")].set_attr(T=value),
            }
            lookup[f"T_sc_out {unit}"] = {
                "get": lambda unit=unit: self.states[(unit, "sc_out")].T.val,
                "set": lambda value, unit=unit: self.states[(unit, "sc_out")].set_attr(T=value),
            }
            if kind == "B":
                lookup[f"T_dshl_out {unit}"] = {
                    "get": lambda unit=unit: self.states[(unit, "dshl_out")].T.val,
                    "set": lambda value, unit=unit: self.states[(unit, "dshl_out")].set_attr(T=value),
                }
        for unit in range(1, len(self.units)):
            lookup[f"load share {unit}"] = {
                "get": lambda unit=unit: self.load_share[unit - 1],
                "set": lambda value, unit=unit: self.set_load_share(unit, value),
            }
        lookup["dT_min"] = {"get": lambda: float(self.composite_temperature_difference()[1].min())}
        return lookup

    def _create_water(self):
        """No water network: one duty per unit over all its heat sinks."""
        self.water = {}
        self.unit_boundaries = {}
        self.unit_duty = {}
        for unit, streams in self.hot_streams.items():
            self.unit_duty[unit] = UserDefinedEquation(
                f"hp{unit} duty", load_share_func, load_share_dependents,
                conns=[c for _, c_in, c_out in streams for c in (c_in, c_out)],
                params={"Q": self.load_share[unit - 1] * self.Q_SINK * 1e3}, infer_composition=False
            )
        self.nw.add_ude(*self.unit_duty.values())

    def _create_load_share(self):
        """The duties of :py:meth:`_create_water` replace the load share
        equation of the water network."""

    def _specify_sink_side(self):
        for hx in self.sink_side.values():
            hx.set_attr(pr=1)

    def set_sink_temperatures(self, temperatures):
        """Water inlet and outlet temperature of the cold composite curve."""
        self.T_sink = tuple(temperatures)

    def set_load_shares(self, shares):
        self.load_share = tuple(shares)
        for unit, ude in self.unit_duty.items():
            ude.params["Q"] = shares[unit - 1] * self.Q_SINK * 1e3

    def set_load_share(self, unit, value):
        shares = list(self.load_share[:-1])
        shares[unit - 1] = value
        self.set_load_shares(shares + [1 - sum(shares)])

    def start_from(self, plant):
        """Initial specification from a solved plant with a water network:
        its key temperatures, intermediate pressures and load shares."""
        parameters = {}
        for unit, kind in enumerate(self.units, start=1):
            parameters[f"T_cond {unit}"] = plant.states[(unit, "cond_in")].T.val
            parameters[f"T_sc_out {unit}"] = plant.states[(unit, "sc_out")].T.val
            if kind == "B":
                parameters[f"T_dshl_out {unit}"] = plant.states[(unit, "dshl_out")].T.val
                parameters[f"p_int {unit}"] = plant.intermediate[unit].p.val
        self.set_parameters(**parameters)
        self.set_load_shares(plant.load_share)

    # -- composite curves -----------------------------------------------------

    def hot_composite(self):
        """Hot composite curve (Q from the cold end in W, T in degC) of all
        refrigerant and oil streams."""
        streams = []
        for unit_streams in self.hot_streams.values():
            for _, c_in, c_out in unit_streams:
                p = c_in.p.val_SI
                h = np.linspace(c_in.h.val_SI, c_out.h.val_SI, 12)
                T = np.array([T_mix_ph(p, hi, c_in.fluid_data, c_in.mixing_rule) for hi in h])
                # condensation: give the constant temperature a tiny width so
                # the latent heat sits on a vertical segment of the composite
                if T.max() - T.min() < 1e-6:
                    T = np.array([T.min(), T.min() + 1e-6])
                    h = np.array([c_out.h.val_SI, c_in.h.val_SI])
                else:
                    order = np.argsort(T)
                    T, h = T[order], h[order]
                streams.append((c_in.m.val_SI, T, h))
        T_grid = np.unique(np.concatenate([T for _, T, _ in streams]))
        Q = np.zeros_like(T_grid)
        for m, T, h in streams:
            Q += m * (np.interp(T_grid, T, h) - h[0])
        return Q, T_grid - 273.15

    def cold_composite(self, n=61):
        """Cold composite curve (Q from the cold end in W, T in degC) of the
        district heating water."""
        T_in, T_out = self.T_sink
        T = np.linspace(T_in, T_out, n)
        h = np.array([PropsSI("H", "T", Ti + 273.15, "P", self.P_WATER * 1e5, WATER) for Ti in T])
        return (h - h[0]) * self.Q_SINK * 1e3 / (h[-1] - h[0]), T

    def composite_temperature_difference(self, n=N_GRID):
        """Temperature difference between hot and cold composite on a heat
        grid from the cold end."""
        Q_hot, T_hot = self.hot_composite()
        Q_cold, T_cold = self.cold_composite()
        Q = np.linspace(0, min(Q_hot[-1], Q_cold[-1]), n)
        return Q, np.interp(Q, Q_hot, T_hot) - np.interp(Q, Q_cold, T_cold)

    # -- results --------------------------------------------------------------

    def result_tables(self):
        rows = []
        for unit, kind in enumerate(self.units, start=1):
            row = {"unit": unit, "item": "unit"}
            if kind == "B":
                row["T_lp_dis"] = self.states[(unit, "lp_dis")].T.val
                row["T_hp_dis"] = self.states[(unit, "hp_dis")].T.val
            rows.append(row)
        units = pd.DataFrame(rows).set_index(["unit", "item"])
        plant = pd.DataFrame(
            [(0, "plant", self.cop(), self.get_parameter("dT_min"))], columns=["unit", "item", "COP", "dT_min"]
        ).set_index(["unit", "item"])
        return {"optimum": pd.concat([plant, units])}


class HP21TargetC1B(PinchTarget, HP21C1B):
    """Pinch target of C 1B."""


class HP21TargetC2A(PinchTarget, HP21C2A):
    """Pinch target of C 2A."""


class HP21TargetC2B(PinchTarget, HP21C2B):
    """Pinch target of C 2B."""


class HP21TargetC3A(PinchTarget, HP21C3A):
    """Pinch target of C 3A."""


class HP21TargetC3B(PinchTarget, HP21C3B):
    """Pinch target of C 3B."""


class HP18Target(PinchTarget, HP18HEN1):
    """Pinch target of the HP-18 cycles (HENopt), oil coolers as hot
    streams, load share fixed at 45/55 %."""

    def result_tables(self):
        tables = super().result_tables()
        stages = pd.DataFrame(
            [
                (unit, "unit", self.compressors()[(unit, "low")].P.val, self.compressors()[(unit, "high")].P.val)
                for unit in self.intermediate
            ],
            columns=["unit", "item", "W_low", "W_high"]
        ).set_index(["unit", "item"])
        return {"optimum": tables["optimum"].combine_first(stages)}

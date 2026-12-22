"""sCO2 cycle for waste heat recovery at design and part load, after Alfani
et al. (2021).

Simple recuperated cycle with recuperator bypass (SRCB): a part of the
compressed CO2 bypasses the recuperator and is heated by the flue gas in
the bypass heat exchanger (BHE), downstream of the primary heat exchanger
(PHE). Both streams mix at the same temperature in front of the PHE. Heat
is rejected to cooling water in the heat rejection unit (HRU).

Topology of Fig. 1 (c) of the paper, with its state numbers:

- CO2: compressor (1 - 2), splitter into the cold side of the recuperator
  (2a - 3a) and the BHE (2b - 3b), merge (3), PHE (3 - 4), turbine (4 - 5),
  hot side of the recuperator (5 - 6), HRU (6 - 1).
- flue gas: PHE (fg1 - fg2), BHE (fg2 - fg3), stack.
- cooling water: pump (w1 - w2), HRU (w2 - w3).

Specifications of the design (Tables 2 and 5):

- isentropic efficiency of compressor, turbine and cooling water pump,
- CO2: temperature and pressure at the compressor inlet, maximum pressure,
  turbine inlet temperature, equal temperatures of both streams in front of
  the merge,
- recuperator: temperature difference at both ends, pressure ratio of the
  hot side, no pressure drop on the cold side (not printed),
- PHE and HRU: pressure drop of the CO2 side (PHE) and pressure ratio of
  the CO2 side (HRU), pressure drop of the cooling water, no pressure drop
  of the flue gas in PHE and BHE,
- flue gas: mass flow, temperature and pressure at the inlet, stack
  temperature,
- cooling water: temperature and pressure at the inlet and at the outlet.

Workflow:

1. The network is solved with the optimum design of the paper (Tables 2 and
   5), :py:meth:`SCO2RecuperatorBypass.store_design` stores the design
   values.
2. :py:meth:`SCO2RecuperatorBypass.set_part_load_specifications` replaces
   the temperature differences and pressure drops of the design by
   part-load equations (user defined equations).
3. :py:meth:`SCO2RecuperatorBypass.set_operating_point` sets one point of
   Table 10, then solve in design mode.

The part-load model is not the model of the paper. The paper sizes the heat
exchangers (geometry, correlations for heat transfer and pressure drop) and
uses turbomachinery maps of a manufacturer that are only shown as figures.
Here:

- turbomachinery: maximum and minimum cycle pressure, turbine inlet
  temperature and both isentropic efficiencies are inputs from Table 10,
- heat exchangers: the heat transfer capability UA of the design (30
  sections, as in the paper) is scaled with the mass flows: exponent 0.8 for
  cooling water and 0.6 for the flue gas (Eq. 8 of the paper), 0.8 for CO2
  (Dittus-Boelter and Gnielinski of Table 4), with the split of the thermal
  resistance between both sides from Tables 4 and 6 (recuperator: equal
  parts),
- pressure drops: Eq. 7 of the paper on all sides,
- stack and bypass split: the paper holds the stack at 150 degC and keeps
  equal temperatures of both CO2 branches in front of the merge. Both
  together have no solution with the scaled heat exchangers at the minimum
  pressures of Table 10: with equal temperatures the stack is 2 to 39 K too
  hot. The model keeps the stack at 150 degC and leaves the bypass split
  free, so the branches mix at temperatures that differ by 2 to 8 K.
"""
import math

import numpy as np
import pandas as pd

from tespy.components import Compressor
from tespy.components import CycleCloser
from tespy.components import HeatExchanger
from tespy.components import Merge
from tespy.components import Pump
from tespy.components import Sink
from tespy.components import Source
from tespy.components import Splitter
from tespy.components import Turbine
from tespy.connections import Connection
from tespy.connections import Ref
from tespy.models.template import ModelTemplate
from tespy.networks import Network
from tespy.tools import UserDefinedEquation
from tespy.tools.fluid_properties import T_mix_ph
from tespy.tools.fluid_properties.wrappers import IncompressibleFluidWrapper

from reference_sco2 import DESIGN_INPUTS
from reference_sco2 import HEAT_TRANSFER
from reference_sco2 import PART_LOAD

FLUE_GAS = "flue gas"
SECTIONS = 30


def flue_gas_properties():
    """Gas with the constant heat capacity of the paper."""
    T = np.linspace(50.0, 650.0, 7)
    return {
        "temperature_data": T + 273.15,
        "heat_capacity_data": np.full(T.shape, DESIGN_INPUTS["cp_flue_gas"] * 1e3),
        "density_data": np.full(T.shape, 0.6),
        "viscosity_data": np.full(T.shape, 3e-5),
    }


def lmtd(dt_a, dt_b, dt_min=0.05):
    """Logarithmic mean with a linear continuation below :code:`dt_min`."""
    a, b = max(dt_a, dt_min), max(dt_b, dt_min)
    if abs(a - b) < 1e-9:
        value, slope_a, slope_b = (a + b) / 2, 0.5, 0.5
    else:
        log = math.log(a / b)
        value = (a - b) / log
        slope_a = (log - (a - b) / a) / log ** 2
        slope_b = ((a - b) / b - log) / log ** 2
    return value + slope_a * (dt_a - a) + slope_b * (dt_b - b)


def inverse_lmtd(dt_a, dt_b, dt_min=0.05):
    """1 / LMTD of a section, continued linearly below :code:`dt_min`: a
    section with a temperature cross then asks for a large UA that still
    grows with the cross, so the solver is pushed out of it."""
    value = lmtd(dt_a, dt_b, dt_min)
    if value >= dt_min:
        return 1 / value
    return 1 / dt_min + (dt_min - value) / dt_min ** 2


def node_temperature_differences(hot_in, hot_out, cold_in, cold_out):
    """Temperature difference at the ends of all sections of equal duty of
    a counter flow heat exchanger, from the cold to the hot end."""
    dT = []
    for k in range(SECTIONS + 1):
        f = k / SECTIONS
        T_hot = T_mix_ph(
            hot_out.p.val_SI + f * (hot_in.p.val_SI - hot_out.p.val_SI),
            hot_out.h.val_SI + f * (hot_in.h.val_SI - hot_out.h.val_SI),
            hot_in.fluid_data, hot_in.mixing_rule
        )
        T_cold = T_mix_ph(
            cold_in.p.val_SI + f * (cold_out.p.val_SI - cold_in.p.val_SI),
            cold_in.h.val_SI + f * (cold_out.h.val_SI - cold_in.h.val_SI),
            cold_in.fluid_data, cold_in.mixing_rule
        )
        dT.append(T_hot - T_cold)
    return dT


def section_temperature_differences(hot_in, hot_out, cold_in, cold_out):
    """Logarithmic mean temperature difference of every section."""
    dT = node_temperature_differences(hot_in, hot_out, cold_in, cold_out)
    return [lmtd(dT[k], dT[k + 1]) for k in range(SECTIONS)]


def sectioned_UA(hot_in, hot_out, cold_in, cold_out):
    """Heat transfer capability in W/K: sum of duty over logarithmic mean
    temperature difference of the sections (Eq. 6 of the paper for U A)."""
    Q = hot_in.m.val_SI * (hot_in.h.val_SI - hot_out.h.val_SI) / SECTIONS
    dT = node_temperature_differences(hot_in, hot_out, cold_in, cold_out)
    return sum(Q * inverse_lmtd(dT[k], dT[k + 1]) for k in range(SECTIONS))


# -- part-load equations -----------------------------------------------------

def heat_transfer_func(ude):
    """UA of the sections equals the design value scaled with the mass
    flows: 1 / UA = r_hot / x_hot^a_hot + r_cold / x_cold^a_cold in terms of
    the design shares r of the thermal resistance and the relative mass
    flows x."""
    hot_in, _, cold_in, _ = ude.conns
    d = ude.params
    resistance = (
        d["r_hot"] * (hot_in.m.val_SI / d["m_hot"]) ** -d["a_hot"]
        + d["r_cold"] * (cold_in.m.val_SI / d["m_cold"]) ** -d["a_cold"]
    )
    return sectioned_UA(*ude.conns) * resistance / d["UA"] - 1


def heat_transfer_dependents(ude):
    hot_in, _, cold_in, _ = ude.conns
    return [hot_in.m, cold_in.m] + [v for c in ude.conns for v in (c.p, c.h)]


def pressure_drop_func(ude):
    """Eq. 7: dp = dp_des (rho_des / rho) (m / m_des)^2 with the mean
    specific volume of inlet and outlet."""
    c_in, c_out = ude.conns
    d = ude.params
    v = (c_in.calc_vol() + c_out.calc_vol()) / 2
    dp = d["dp"] * v / d["v"] * (c_in.m.val_SI / d["m"]) ** 2
    return (c_in.p.val_SI - c_out.p.val_SI - dp) / 1e4


def pressure_drop_dependents(ude):
    c_in, c_out = ude.conns
    return [c_in.m, c_in.p, c_in.h, c_out.p, c_out.h]


class SCO2RecuperatorBypass(ModelTemplate):
    """SRCB configuration of Alfani et al. (2021)."""

    def _parameter_lookup(self):
        return {}

    def _create_network(self):
        self.nw = Network(iterinfo=False)
        self.nw.units.set_defaults(
            temperature="degC", pressure="bar", pressure_difference="bar", enthalpy="kJ/kg",
            power="MW", heat="MW", temperature_difference="delta_degC"
        )

        # components
        self.cycle_closer = CycleCloser("cycle closer")
        self.compressor = Compressor("compressor")
        self.splitter = Splitter("bypass splitter", num_out=2)
        self.recuperator = HeatExchanger("recuperator")
        self.bhe = HeatExchanger("bypass heat exchanger")
        self.merge = Merge("bypass merge", num_in=2)
        self.phe = HeatExchanger("primary heat exchanger")
        self.turbine = Turbine("turbine")
        self.hru = HeatExchanger("heat rejection unit")
        self.flue_gas_source = Source("flue gas source")
        self.stack = Sink("stack")
        self.water_source = Source("cooling water source")
        self.water_pump = Pump("cooling water pump")
        self.water_sink = Sink("cooling water sink")

        # CO2, state numbers of Fig. 1
        self.c1 = Connection(self.cycle_closer, "out1", self.compressor, "in1", label="c1")
        self.c2 = Connection(self.compressor, "out1", self.splitter, "in1", label="c2")
        self.c2a = Connection(self.splitter, "out1", self.recuperator, "in2", label="c2a")
        self.c2b = Connection(self.splitter, "out2", self.bhe, "in2", label="c2b")
        self.c3a = Connection(self.recuperator, "out2", self.merge, "in1", label="c3a")
        self.c3b = Connection(self.bhe, "out2", self.merge, "in2", label="c3b")
        self.c3 = Connection(self.merge, "out1", self.phe, "in2", label="c3")
        self.c4 = Connection(self.phe, "out2", self.turbine, "in1", label="c4")
        self.c5 = Connection(self.turbine, "out1", self.recuperator, "in1", label="c5")
        self.c6 = Connection(self.recuperator, "out1", self.hru, "in1", label="c6")
        self.c1_return = Connection(self.hru, "out1", self.cycle_closer, "in1", label="c1_return")
        self.nw.add_conns(
            self.c1, self.c2, self.c2a, self.c2b, self.c3a, self.c3b, self.c3, self.c4, self.c5,
            self.c6, self.c1_return,
        )

        # flue gas
        self.fg1 = Connection(self.flue_gas_source, "out1", self.phe, "in1", label="fg1")
        self.fg2 = Connection(self.phe, "out1", self.bhe, "in1", label="fg2")
        self.fg3 = Connection(self.bhe, "out1", self.stack, "in1", label="fg3")
        self.nw.add_conns(self.fg1, self.fg2, self.fg3)

        # cooling water
        self.w1 = Connection(self.water_source, "out1", self.water_pump, "in1", label="w1")
        self.w2 = Connection(self.water_pump, "out1", self.hru, "in2", label="w2")
        self.w3 = Connection(self.hru, "out2", self.water_sink, "in1", label="w3")
        self.nw.add_conns(self.w1, self.w2, self.w3)

        self.set_specifications()

    def set_specifications(self):
        """Optimum design of the SRCB configuration, Tables 2 and 5."""
        d = DESIGN_INPUTS

        # machines
        self.compressor.set_attr(eta_s=d["eta_compressor"])
        self.turbine.set_attr(eta_s=d["eta_turbine"])
        self.water_pump.set_attr(eta_s=d["eta_water_pump"])

        # heat exchangers. The paper calculates a pressure drop on the cold
        # side of the recuperator but does not print it. It is neglected,
        # the pressure ratio of the turbine in Table 6 (3.06) leaves at most
        # 0.25 bar. The CO2 side of the BHE has the pressure drop of the
        # bypassed recuperator side, which splitter and merge enforce, so it
        # is not specified.
        self.recuperator.set_attr(
            pr1=d["pr_recuperator_hot"], pr2=1, ttd_u=d["dT_recuperator_hot_end"],
            ttd_l=d["dT_recuperator_pinch"]
        )
        self.bhe.set_attr(pr1=1)
        self.phe.set_attr(pr1=1, dp2=d["dp_phe"])
        self.hru.set_attr(pr1=d["pr_hru"], dp2=d["dp_cooling_water"])

        # CO2
        self.c1.set_attr(fluid={"CO2": 1}, T=d["T_compressor_in"], p=d["p_min"])
        self.c2.set_attr(p=d["p_max"])
        self.c3b.set_attr(T=Ref(self.c3a, 1, 0))
        self.c4.set_attr(T=d["T_turbine_in"])

        # flue gas
        self.fg1.set_attr(
            fluid={FLUE_GAS: 1}, fluid_engines={FLUE_GAS: IncompressibleFluidWrapper},
            fluid_wrapper_kwargs={FLUE_GAS: flue_gas_properties()},
            m=d["m_flue_gas"], T=d["T_flue_gas"], p=1.013
        )
        self.fg3.set_attr(T=d["T_stack"])

        # cooling water
        self.w1.set_attr(fluid={"water": 1}, T=d["T_cooling_water"], p=1.5)
        self.w3.set_attr(T=d["T_cooling_water"] + d["dT_cooling_water"], p=1.5)

    # -- design values --------------------------------------------------------

    def _resistance_shares(self, name):
        """Design shares of the thermal resistance of hot and cold side."""
        if name == "recuperator":
            return 0.5, 0.5
        data = HEAT_TRANSFER.loc[name]
        outer = data["U_int"] / (data["htc_ext"] * data["fin_ratio"] * data["A_ext"] / data["A_int"])
        # flue gas is the hot side of PHE and BHE, cooling water the cold
        # side of the HRU
        return (1 - outer, outer) if name == "hru" else (outer, 1 - outer)

    def store_design(self):
        """Design values the part-load equations refer to."""
        # heat transfer: UA of the sections, mass flows, shares of the
        # thermal resistance and exponents of the mass flow ratios (0.6 for
        # the flue gas, 0.8 for CO2 and cooling water)
        self.heat_exchanger_design = {}
        r_hot, r_cold = self._resistance_shares("recuperator")
        self.heat_exchanger_design["recuperator"] = {
            "UA": sectioned_UA(self.c5, self.c6, self.c2a, self.c3a),
            "m_hot": self.c5.m.val_SI, "m_cold": self.c2a.m.val_SI,
            "r_hot": r_hot, "r_cold": r_cold, "a_hot": 0.8, "a_cold": 0.8,
        }
        r_hot, r_cold = self._resistance_shares("bhe")
        self.heat_exchanger_design["bhe"] = {
            "UA": sectioned_UA(self.fg2, self.fg3, self.c2b, self.c3b),
            "m_hot": self.fg2.m.val_SI, "m_cold": self.c2b.m.val_SI,
            "r_hot": r_hot, "r_cold": r_cold, "a_hot": 0.6, "a_cold": 0.8,
        }
        r_hot, r_cold = self._resistance_shares("phe")
        self.heat_exchanger_design["phe"] = {
            "UA": sectioned_UA(self.fg1, self.fg2, self.c3, self.c4),
            "m_hot": self.fg1.m.val_SI, "m_cold": self.c3.m.val_SI,
            "r_hot": r_hot, "r_cold": r_cold, "a_hot": 0.6, "a_cold": 0.8,
        }
        r_hot, r_cold = self._resistance_shares("hru")
        self.heat_exchanger_design["hru"] = {
            "UA": sectioned_UA(self.c6, self.c1_return, self.w2, self.w3),
            "m_hot": self.c6.m.val_SI, "m_cold": self.w2.m.val_SI,
            "r_hot": r_hot, "r_cold": r_cold, "a_hot": 0.8, "a_cold": 0.8,
        }

        # pressure drops: pressure difference, mass flow and mean specific
        # volume of inlet and outlet
        self.pressure_drop_design = {}
        self.pressure_drop_design["recuperator hot side"] = {
            "dp": self.c5.p.val_SI - self.c6.p.val_SI, "m": self.c5.m.val_SI,
            "v": (self.c5.calc_vol() + self.c6.calc_vol()) / 2,
        }
        self.pressure_drop_design["phe co2 side"] = {
            "dp": self.c3.p.val_SI - self.c4.p.val_SI, "m": self.c3.m.val_SI,
            "v": (self.c3.calc_vol() + self.c4.calc_vol()) / 2,
        }
        self.pressure_drop_design["hru co2 side"] = {
            "dp": self.c6.p.val_SI - self.c1_return.p.val_SI, "m": self.c6.m.val_SI,
            "v": (self.c6.calc_vol() + self.c1_return.calc_vol()) / 2,
        }
        self.pressure_drop_design["hru water side"] = {
            "dp": self.w2.p.val_SI - self.w3.p.val_SI, "m": self.w2.m.val_SI,
            "v": (self.w2.calc_vol() + self.w3.calc_vol()) / 2,
        }

    # -- part load ------------------------------------------------------------

    def set_part_load_specifications(self):
        """Replace the design specifications of the heat exchangers by the
        part-load equations. Requires :py:meth:`store_design`."""
        # design specifications that the part-load equations replace
        self.recuperator.set_attr(ttd_u=None, ttd_l=None, pr1=None)
        self.phe.set_attr(dp2=None)
        self.hru.set_attr(pr1=None, dp2=None)
        self.w3.set_attr(T=None)
        # with equal mixing temperatures the stack cannot reach 150 degC, see
        # the module docstring
        self.c3b.set_attr(T=None)

        # heat transfer, connections: hot in, hot out, cold in, cold out
        self.recuperator_heat_transfer = UserDefinedEquation(
            "recuperator heat transfer", heat_transfer_func, heat_transfer_dependents,
            conns=[self.c5, self.c6, self.c2a, self.c3a], params=self.heat_exchanger_design["recuperator"]
        )
        self.bhe_heat_transfer = UserDefinedEquation(
            "bhe heat transfer", heat_transfer_func, heat_transfer_dependents,
            conns=[self.fg2, self.fg3, self.c2b, self.c3b], params=self.heat_exchanger_design["bhe"]
        )
        self.phe_heat_transfer = UserDefinedEquation(
            "phe heat transfer", heat_transfer_func, heat_transfer_dependents,
            conns=[self.fg1, self.fg2, self.c3, self.c4], params=self.heat_exchanger_design["phe"]
        )
        self.hru_heat_transfer = UserDefinedEquation(
            "hru heat transfer", heat_transfer_func, heat_transfer_dependents,
            conns=[self.c6, self.c1_return, self.w2, self.w3], params=self.heat_exchanger_design["hru"]
        )
        self.nw.add_ude(
            self.recuperator_heat_transfer, self.bhe_heat_transfer, self.phe_heat_transfer,
            self.hru_heat_transfer,
        )

        # pressure drops, connections: inlet, outlet
        self.recuperator_hot_pressure_drop = UserDefinedEquation(
            "recuperator hot side pressure drop", pressure_drop_func, pressure_drop_dependents,
            conns=[self.c5, self.c6], params=self.pressure_drop_design["recuperator hot side"]
        )
        self.phe_co2_pressure_drop = UserDefinedEquation(
            "phe co2 side pressure drop", pressure_drop_func, pressure_drop_dependents,
            conns=[self.c3, self.c4], params=self.pressure_drop_design["phe co2 side"]
        )
        self.hru_co2_pressure_drop = UserDefinedEquation(
            "hru co2 side pressure drop", pressure_drop_func, pressure_drop_dependents,
            conns=[self.c6, self.c1_return], params=self.pressure_drop_design["hru co2 side"]
        )
        self.hru_water_pressure_drop = UserDefinedEquation(
            "hru water side pressure drop", pressure_drop_func, pressure_drop_dependents,
            conns=[self.w2, self.w3], params=self.pressure_drop_design["hru water side"]
        )
        self.nw.add_ude(
            self.recuperator_hot_pressure_drop, self.phe_co2_pressure_drop, self.hru_co2_pressure_drop,
            self.hru_water_pressure_drop,
        )

    def set_operating_point(self, strategy, load):
        """A part-load point of Table 10: flue gas flow in % of the design,
        cycle pressures, turbine inlet temperature and the efficiencies of
        turbine and compressor."""
        point = PART_LOAD.loc[(strategy, load)]
        self.fg1.set_attr(m=DESIGN_INPUTS["m_flue_gas"] * load / 100)
        self.c4.set_attr(T=point["T_turbine_in"])
        self.c2.set_attr(p=point["p_max"])
        self.c1.set_attr(p=point["p_min"])
        self.turbine.set_attr(eta_s=point["eta_turbine"] / 100)
        self.compressor.set_attr(eta_s=point["eta_compressor"] / 100)

    # -- results --------------------------------------------------------------

    def turbine_power(self):
        """Electric power of the generator in MW."""
        return -self.turbine.P.val * DESIGN_INPUTS["eta_electric"]

    def compressor_power(self):
        """Electric power of the compressor motor in MW."""
        return self.compressor.P.val / DESIGN_INPUTS["eta_electric"]

    def auxiliary_power(self):
        """Electric power of the cooling water pump in MW."""
        return self.water_pump.P.val / DESIGN_INPUTS["eta_electric"]

    def net_power(self):
        return self.turbine_power() - self.compressor_power() - self.auxiliary_power()

    def heat_input(self):
        """Heat from the flue gas in MW."""
        return -self.phe.Q.val - self.bhe.Q.val

    def design_results(self):
        """Results of the design in the format of the reference (index
        table, point, item, quantity)."""
        # the mean temperature difference of Table 6 is the mean over the
        # sections
        recuperator = (self.c5, self.c6, self.c2a, self.c3a)
        bhe = (self.fg2, self.fg3, self.c2b, self.c3b)
        phe = (self.fg1, self.fg2, self.c3, self.c4)
        hru = (self.c6, self.c1_return, self.w2, self.w3)
        mean_dT = {
            "recuperator": float(np.mean(section_temperature_differences(*recuperator))),
            "bhe": float(np.mean(section_temperature_differences(*bhe))),
            "phe": float(np.mean(section_temperature_differences(*phe))),
            "hru": float(np.mean(section_temperature_differences(*hru))),
        }
        rows = [
            ("plant", "eta_cycle", self.net_power() / self.heat_input() * 100),
            ("turbine", "P_el", self.turbine_power()),
            ("compressor", "P_el", self.compressor_power()),
            ("cooling_water_pump", "P_aux", self.auxiliary_power() * 1e3),
            ("turbine", "m", self.c4.m.val_SI),
            ("bypass", "m", self.c2b.m.val_SI),
            ("cooling_water", "m", self.w1.m.val_SI),
            ("hru", "Q", abs(self.hru.Q.val)), ("hru", "dT_mean", mean_dT["hru"]),
            ("recuperator", "Q", abs(self.recuperator.Q.val)),
            ("recuperator", "dT_mean", mean_dT["recuperator"]),
            ("bhe", "Q", abs(self.bhe.Q.val)), ("bhe", "dT_mean", mean_dT["bhe"]),
            ("phe", "Q", abs(self.phe.Q.val)), ("phe", "dT_mean", mean_dT["phe"]),
        ]
        table = pd.DataFrame(rows, columns=["item", "quantity", "value"])
        table["table"], table["point"] = "design", 100
        return table.set_index(["table", "point", "item", "quantity"])["value"]

    def part_load_results(self, point):
        rows = [
            ("P_aux", self.auxiliary_power()), ("P_net", self.net_power()),
        ]
        table = pd.DataFrame(rows, columns=["quantity", "value"])
        table["table"], table["point"], table["item"] = "part_load", point, "plant"
        return table.set_index(["table", "point", "item", "quantity"])["value"]

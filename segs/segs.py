"""Power block of a 30 MWe SEGS plant at design and part load, after Lippke.

F. Lippke (1995), Simulation of the Part-Load Behavior of a 30 MWe SEGS
Plant, SAND95-1293. The solar field and the heat transfer fluid pump are not
part of the model, the heat transfer fluid enters at its field outlet
temperature.

Topology of Fig. 2 of the report, the connections carry the stream names of
:code:`reference_segs.STREAMS`:

- Heat transfer fluid: split into two parallel flows, one through
  superheater, boiler and oil preheater, one through the reheater.
- Steam generator: feedwater through oil preheater, boiler and superheater
  to the main steam.
- Turbine: valve and two HP stages with an extraction between them and one
  at the HP exhaust, reheater, five LP stages with an extraction behind each
  of the first four. Two leakage streams bypass the turbine: main steam to
  the feedwater tank, hot reheat steam to the first LP preheater.
- Condensate: condenser on cooling water, condensate pump, LP preheaters 1
  to 3. Preheater 3 takes LP extraction 2, preheater 2 LP extraction 3,
  preheater 1 LP extraction 4 and leakage 2. The drains cascade through
  valves from preheater 3 to 2 to 1 to the condenser.
- Feedwater: feedwater tank (LP extraction 1, leakage 1 and the drain of HP
  preheater 1 through the tank inlet valve), feed pump, HP preheaters 1 and
  2. Preheater 2 takes HP extraction 1, preheater 1 HP extraction 2 and the
  drain of preheater 2.

Preheaters: one heat exchanger each. The steam side has a pressure drop and
the drain leaves as saturated liquid at the pressure behind it.

Specifications of the design case (100 % solar load, states of Fig. 4,
stages of Table 3):

- heat transfer fluid: inlet temperature and pressure, outlet temperatures
  behind oil preheater and reheater, no pressure drop on the oil side,
- steam generator: temperature and pressure behind the oil preheater,
  saturated vapor behind the boiler, temperature, pressure and mass flow of
  the main steam,
- turbine: isentropic efficiency and outlet pressure of every stage, no
  pressure drop of the valve, temperature and pressure of the hot reheat
  steam, both leakage flows,
- condenser: no pressure drops, saturated condensate, cooling water inlet
  temperature, pressure and mass flow,
- preheaters: temperature and pressure of the water behind each of them
  (no pressure behind LP preheater 3, it enters the tank), saturated drains
  at the temperature of the figure,
- feedwater tank: pressure, saturated liquid at the outlet,
- pumps: outlet temperature and pressure.

Specifications at part load (Eqs. 16-20 of the report as user defined
equations with the design values of the first solve, instead of the design
specifications above):

- turbine stages: Stodola's law (Eq. 17) and stage efficiency (Eq. 16),
  the valve in front of the HP turbine is free,
- heat exchangers: heat transfer capability (Eq. 19), the boiler with two
  zones; hot reheat temperature equal to the main steam temperature,
- pressure drops of the water and steam sides and of the tank inlet valve
  (Eq. 18), drains stay saturated,
- pumps: efficiency (Eq. 20),
- load: gross electric power instead of the main steam flow.

Workflow:

1. Solve the design case, then :py:meth:`SEGSPowerBlock.store_design` stores
   the design values of all components.
2. :py:meth:`SEGSPowerBlock.set_part_load_specifications` replaces the
   design specifications by the part-load equations.
3. :py:meth:`SEGSPowerBlock.set_operating_point` sets the gross electric
   power and the boundary conditions of a part-load case, then solve in
   design mode: the network starts from the previous solution.
"""
import math

import numpy as np
import pandas as pd

from tespy.components import CycleCloser
from tespy.components import HeatExchanger
from tespy.components import Merge
from tespy.components import Pump
from tespy.components import Sink
from tespy.components import Source
from tespy.components import Splitter
from tespy.components import Turbine
from tespy.components import Valve
from tespy.connections import Connection
from tespy.connections import Ref
from tespy.models.template import ModelTemplate
from tespy.networks import Network
from tespy.tools import UserDefinedEquation
from tespy.tools.fluid_properties import T_mix_ph
from tespy.tools.fluid_properties import T_sat_p
from tespy.tools.fluid_properties import h_mix_pQ
from tespy.tools.fluid_properties import isentropic
from tespy.tools.fluid_properties.wrappers import IncompressibleFluidWrapper

from reference_segs import POWER
from reference_segs import STREAMS
from reference_segs import TURBINE_DESIGN

WATER = {"water": 1}
HTF = "htf"
ETA_GENERATOR = 0.97
# Eq. 16, dependency of the stage efficiency on the pressure ratio
ALPHA = 0.1
# Eq. 20, shape of the pump efficiency curve (constant speed pumps)
E_PUMP = 0.0

# temperature in degC and enthalpy in kJ/kg of the heat transfer fluid as
# printed in Figs. 4, 8 and 9 (streams in front of the field pump)
HTF_ENTHALPY = pd.DataFrame([
    (391.0, 818.4), (378.6, 783.6), (301.4, 583.2), (300.3, 580.6), (297.8, 574.4),
    (297.2, 573.1), (296.6, 571.4), (292.9, 562.6), (260.0, 485.9), (256.7, 478.3),
    (246.8, 456.2),
], columns=["T", "h"])


def htf_properties():
    """Property data of the heat transfer fluid of EASY: linear heat
    capacity from a quadratic fit of the printed enthalpies. Density and
    viscosity are not used by the model (no oil side pressure drop)."""
    T_ref = 300.0
    a, b, _ = np.polyfit(HTF_ENTHALPY["T"] - T_ref, HTF_ENTHALPY["h"], 2)
    T = np.linspace(240.0, 400.0, 9)
    return {
        "temperature_data": T + 273.15,
        "heat_capacity_data": (2 * a * (T - T_ref) + b) * 1e3,
        "density_data": np.full(T.shape, 800.0),
        "viscosity_data": np.full(T.shape, 2e-4),
    }


def lmtd(dt_a, dt_b, dt_min=0.05):
    """Logarithmic mean. Below :code:`dt_min` it continues linearly, so the
    heat transfer equations keep their slope for iterates with a temperature
    cross and cannot settle there."""
    a, b = max(dt_a, dt_min), max(dt_b, dt_min)
    if abs(a - b) < 1e-9:
        value, slope_a, slope_b = (a + b) / 2, 0.5, 0.5
    else:
        log = math.log(a / b)
        value = (a - b) / log
        slope_a = (log - (a - b) / a) / log ** 2
        slope_b = ((a - b) / b - log) / log ** 2
    return value + slope_a * (dt_a - a) + slope_b * (dt_b - b)


def terminal_lmtd(hot_in, hot_out, cold_in, cold_out):
    return lmtd(hot_in.calc_T() - cold_out.calc_T(), hot_out.calc_T() - cold_in.calc_T())


def terminals(heat_exchanger):
    """Connections of a heat exchanger: hot inlet, hot outlet, cold inlet,
    cold outlet."""
    return [heat_exchanger.inl[0], heat_exchanger.outl[0], heat_exchanger.inl[1], heat_exchanger.outl[1]]


def terminal_UA(heat_exchanger):
    """Heat transfer capability in W/K as defined in the report: duty over
    the logarithmic mean of the terminal temperature differences."""
    hot_in, hot_out, cold_in, cold_out = terminals(heat_exchanger)
    return (
        hot_in.m.val_SI * (hot_in.h.val_SI - hot_out.h.val_SI)
        / terminal_lmtd(hot_in, hot_out, cold_in, cold_out)
    )


def two_zone_UA(hot_in, hot_out, cold_in, cold_out):
    """Heat transfer capability of the steam generator in W/K: water
    preheating to saturation and evaporation as two counter flow zones with
    the same heat transfer coefficient, UA = sum of duty over the
    logarithmic mean temperature difference of the zones."""
    p = cold_in.p.val_SI
    T_sat = T_sat_p(p, cold_in.fluid_data)
    h_liquid = h_mix_pQ(p, 0, cold_in.fluid_data)
    Q_preheat = cold_in.m.val_SI * (h_liquid - cold_in.h.val_SI)
    Q_evaporate = cold_in.m.val_SI * (cold_out.h.val_SI - h_liquid)
    h_hot_mid = hot_out.h.val_SI + Q_preheat / hot_in.m.val_SI
    T_hot_mid = T_mix_ph(hot_in.p.val_SI, h_hot_mid, hot_in.fluid_data, hot_in.mixing_rule)
    dt_preheat = lmtd(T_hot_mid - T_sat, hot_out.calc_T() - cold_in.calc_T())
    dt_evaporate = lmtd(hot_in.calc_T() - cold_out.calc_T(), T_hot_mid - T_sat)
    return Q_preheat / dt_preheat + Q_evaporate / dt_evaporate


# -- design values the part-load equations refer to ---------------------------

def stage_design(turbine):
    """Mass flow, pressures and efficiency of a turbine stage (Eqs. 16,
    17)."""
    c_in, c_out = turbine.inl[0], turbine.outl[0]
    return {
        "m": c_in.m.val_SI, "p_in": c_in.p.val_SI, "p_out": c_out.p.val_SI,
        "eta_s": turbine.eta_s.val_SI, "alpha": ALPHA,
    }


def heat_transfer_design(heat_exchanger, UA):
    """Heat transfer capability in W/K and mass flows of a heat exchanger
    (Eq. 19)."""
    hot_in, _, cold_in, _ = terminals(heat_exchanger)
    return {"UA": UA, "m_hot": hot_in.m.val_SI, "m_cold": cold_in.m.val_SI}


def pressure_drop_design(component, side=1):
    """Coefficient of the pressure drop of a component (Eq. 18). Side 1 of
    a heat exchanger is its hot side (steam of the preheaters), side 2 its
    cold side (water)."""
    c_in, c_out = component.inl[side - 1], component.outl[side - 1]
    return {"k": (c_in.p.val_SI - c_out.p.val_SI) / c_in.m.val_SI ** 2}


def pump_design(pump):
    """Efficiency and mass flow of a pump (Eq. 20)."""
    return {"eta_s": pump.eta_s.val_SI, "m": pump.inl[0].m.val_SI, "e": E_PUMP}


# -- part-load equations of the report ---------------------------------------

def stodola_func(ude):
    """Eq. 17: (m / m0)^2 = (p1^2 - p2^2) / (p10^2 - p20^2)."""
    c_in, c_out = ude.conns
    design = ude.params
    return (
        (c_in.m.val_SI / design["m"]) ** 2
        - (c_in.p.val_SI ** 2 - c_out.p.val_SI ** 2) / (design["p_in"] ** 2 - design["p_out"] ** 2)
    )


def stodola_dependents(ude):
    c_in, c_out = ude.conns
    return [c_in.m, c_in.p, c_out.p]


def stodola_equation(turbine, design):
    """Stodola's law of a turbine stage."""
    return UserDefinedEquation(
        f"{turbine.label} stodola", stodola_func, stodola_dependents,
        conns=[turbine.inl[0], turbine.outl[0]], params=design, infer_composition=False
    )


def stage_efficiency_func(ude):
    """Eq. 16: eta / eta0 = 1 + alpha ((p1 / p10) / (p2 / p20) - 1)^2."""
    c_in, c_out = ude.conns
    design = ude.params
    ratio = (c_in.p.val_SI / design["p_in"]) / (c_out.p.val_SI / design["p_out"])
    eta = design["eta_s"] * (1 + design["alpha"] * (ratio - 1) ** 2)
    h_out_s = isentropic(
        c_in.p.val_SI, c_in.h.val_SI, c_out.p.val_SI, c_in.fluid_data, c_in.mixing_rule,
        T0=c_in.T.val_SI
    )
    return (c_in.h.val_SI - c_out.h.val_SI - eta * (c_in.h.val_SI - h_out_s)) / 1e3


def stage_efficiency_dependents(ude):
    c_in, c_out = ude.conns
    return [c_in.p, c_in.h, c_out.p, c_out.h]


def stage_efficiency_equation(turbine, design):
    """Part-load efficiency of a turbine stage."""
    return UserDefinedEquation(
        f"{turbine.label} efficiency", stage_efficiency_func, stage_efficiency_dependents,
        conns=[turbine.inl[0], turbine.outl[0]], params=design
    )


def pressure_drop_func(ude):
    """Eq. 18: dp = k m^2."""
    c_in, c_out = ude.conns
    return (c_in.p.val_SI - c_out.p.val_SI - ude.params["k"] * c_in.m.val_SI ** 2) / 1e5


def pressure_drop_dependents(ude):
    c_in, c_out = ude.conns
    return [c_in.p, c_out.p, c_in.m]


def pressure_drop_equation(component, side, design):
    """Part-load pressure drop of side 1 or 2 of a component."""
    return UserDefinedEquation(
        f"{component.label} pressure drop {side}", pressure_drop_func, pressure_drop_dependents,
        conns=[component.inl[side - 1], component.outl[side - 1]], params=design,
        infer_composition=False
    )


def heat_transfer_factor(hot_in, cold_in, design):
    """Eq. 19 with k_m = 1: the heat transfer coefficient is proportional
    to the mean of both relative mass flows."""
    return (hot_in.m.val_SI / design["m_hot"] + cold_in.m.val_SI / design["m_cold"]) / 2


def heat_transfer_func(ude):
    """Duty = UA * terminal logarithmic mean temperature difference with
    the heat transfer capability of Eq. 19."""
    hot_in, hot_out, cold_in, cold_out = ude.conns
    Q = cold_in.m.val_SI * (cold_out.h.val_SI - cold_in.h.val_SI)
    UA = ude.params["UA"] * heat_transfer_factor(hot_in, cold_in, ude.params)
    return (Q - UA * terminal_lmtd(hot_in, hot_out, cold_in, cold_out)) / 1e6


def boiler_func(ude):
    """Steam generator: two zone heat transfer capability, Eq. 19."""
    hot_in, hot_out, cold_in, cold_out = ude.conns
    UA = ude.params["UA"] * heat_transfer_factor(hot_in, cold_in, ude.params)
    return (two_zone_UA(hot_in, hot_out, cold_in, cold_out) - UA) / 1e6


def heat_transfer_dependents(ude):
    hot_in, hot_out, cold_in, cold_out = ude.conns
    return [hot_in.m, cold_in.m] + [v for c in ude.conns for v in (c.p, c.h)]


def heat_transfer_equation(heat_exchanger, design):
    """Part-load heat transfer of a heat exchanger with the terminal
    temperature differences."""
    return UserDefinedEquation(
        f"{heat_exchanger.label} heat transfer", heat_transfer_func, heat_transfer_dependents,
        conns=terminals(heat_exchanger), params=design
    )


def boiler_equation(boiler, design):
    """Part-load heat transfer of the boiler with two zones."""
    return UserDefinedEquation(
        f"{boiler.label} heat transfer", boiler_func, heat_transfer_dependents,
        conns=terminals(boiler), params=design
    )


def pump_efficiency_func(ude):
    """Eq. 20: eta / eta0 = e + 2 (1 - e) m / m0 - (1 - e) (m / m0)^2."""
    c_in, c_out = ude.conns
    design = ude.params
    x = c_in.m.val_SI / design["m"]
    eta = design["eta_s"] * (design["e"] + 2 * (1 - design["e"]) * x - (1 - design["e"]) * x ** 2)
    h_out_s = isentropic(c_in.p.val_SI, c_in.h.val_SI, c_out.p.val_SI, c_in.fluid_data, c_in.mixing_rule)
    return (h_out_s - c_in.h.val_SI - eta * (c_out.h.val_SI - c_in.h.val_SI)) / 1e3


def pump_efficiency_dependents(ude):
    c_in, c_out = ude.conns
    return [c_in.m, c_in.p, c_in.h, c_out.p, c_out.h]


def pump_efficiency_equation(pump, design):
    """Part-load efficiency of a pump."""
    return UserDefinedEquation(
        f"{pump.label} efficiency", pump_efficiency_func, pump_efficiency_dependents,
        conns=[pump.inl[0], pump.outl[0]], params=design
    )


def shaft_power_func(ude):
    """Shaft power of all turbine stages equals the target in W; the
    connections are the inlet and outlet of every stage."""
    pairs = zip(ude.conns[::2], ude.conns[1::2])
    power = sum(c_in.m.val_SI * (c_in.h.val_SI - c_out.h.val_SI) for c_in, c_out in pairs)
    return (power - ude.params["P"]) / 1e6


def shaft_power_dependents(ude):
    pairs = zip(ude.conns[::2], ude.conns[1::2])
    return [v for c_in, c_out in pairs for v in (c_in.m, c_in.h, c_out.h)]


class SEGSPowerBlock(ModelTemplate):
    """Power block of the SEGS plant of Lippke (1995)."""

    def _parameter_lookup(self):
        return {}

    def _create_network(self):
        self.nw = Network(iterinfo=False)
        self.nw.units.set_defaults(
            temperature="degC", pressure="bar", pressure_difference="bar",
            enthalpy="kJ/kg", power="kW", heat="kW"
        )

        # components: steam generator train and reheater on the heat
        # transfer fluid
        self.htf_source = Source("htf source")
        self.htf_splitter = Splitter("htf splitter", num_out=2)
        self.superheater = HeatExchanger("superheater")
        self.boiler = HeatExchanger("boiler")
        self.oil_preheater = HeatExchanger("oil preheater")
        self.reheater = HeatExchanger("reheater")
        self.htf_sink = Sink("htf sink")
        self.htf_sink_reheater = Sink("htf sink reheater")
        self.cycle_closer = CycleCloser("cycle closer")

        # components: turbine stages with extractions, the valve in front of
        # the HP turbine and the splitters of the two leakage streams
        self.leak_splitter_1 = Splitter("leak splitter 1", num_out=2)
        self.hp_valve = Valve("hp valve")
        self.hp_turbine_1 = Turbine("hp turbine 1")
        self.hp_splitter_1 = Splitter("hp splitter 1", num_out=2)
        self.hp_turbine_2 = Turbine("hp turbine 2")
        self.hp_splitter_2 = Splitter("hp splitter 2", num_out=2)
        self.leak_splitter_2 = Splitter("leak splitter 2", num_out=2)
        self.lp_turbine_1 = Turbine("lp turbine 1")
        self.lp_splitter_1 = Splitter("lp splitter 1", num_out=2)
        self.lp_turbine_2 = Turbine("lp turbine 2")
        self.lp_splitter_2 = Splitter("lp splitter 2", num_out=2)
        self.lp_turbine_3 = Turbine("lp turbine 3")
        self.lp_splitter_3 = Splitter("lp splitter 3", num_out=2)
        self.lp_turbine_4 = Turbine("lp turbine 4")
        self.lp_splitter_4 = Splitter("lp splitter 4", num_out=2)
        self.lp_turbine_5 = Turbine("lp turbine 5")

        # components: condenser, condensate pump and the three LP preheaters
        # with their drain cascade to the condenser
        self.condenser_merge = Merge("condenser merge", num_in=2)
        self.condenser = HeatExchanger("condenser")
        self.cooling_water_source = Source("cooling water source")
        self.cooling_water_sink = Sink("cooling water sink")
        self.condensate_pump = Pump("condensate pump")
        self.lp_preheater_1 = HeatExchanger("lp preheater 1")
        self.lp_preheater_2 = HeatExchanger("lp preheater 2")
        self.lp_preheater_3 = HeatExchanger("lp preheater 3")
        self.leak_valve_2 = Valve("leak valve 2")
        self.lp_steam_merge_1 = Merge("lp steam merge 1", num_in=2)
        self.lp_merge_1 = Merge("lp merge 1", num_in=2)
        self.lp_merge_2 = Merge("lp merge 2", num_in=2)
        self.lp_drain_valve_1 = Valve("lp drain valve 1")
        self.lp_drain_valve_2 = Valve("lp drain valve 2")
        self.lp_drain_valve_3 = Valve("lp drain valve 3")

        # components: feedwater tank, feed pump and the two HP preheaters
        # with their drain cascade to the tank
        self.feed_tank = Merge("feedwater tank", num_in=2)
        self.feed_pump = Pump("feed pump")
        self.hp_preheater_1 = HeatExchanger("hp preheater 1")
        self.hp_preheater_2 = HeatExchanger("hp preheater 2")
        self.leak_valve_1 = Valve("leak valve 1")
        self.tank_steam_merge = Merge("tank steam merge", num_in=2)
        self.tank_merge = Merge("tank merge", num_in=2)
        self.tank_valve = Valve("tank inlet")
        self.hp_merge = Merge("hp merge", num_in=2)
        self.hp_drain_valve_1 = Valve("hp drain valve 1")
        self.hp_drain_valve_2 = Valve("hp drain valve 2")

        # heat transfer fluid in parallel through the steam generator train
        # and the reheater
        self.htf_in = Connection(self.htf_source, "out1", self.htf_splitter, "in1", label="htf_in")
        self.htf_superheater_in = Connection(
            self.htf_splitter, "out1", self.superheater, "in1", label="htf_superheater_in"
        )
        self.htf_superheater_out = Connection(self.superheater, "out1", self.boiler, "in1", label="htf_superheater_out")
        self.htf_boiler_out = Connection(self.boiler, "out1", self.oil_preheater, "in1", label="htf_boiler_out")
        self.htf_preheater_out = Connection(self.oil_preheater, "out1", self.htf_sink, "in1", label="htf_preheater_out")
        self.htf_reheater_in = Connection(self.htf_splitter, "out2", self.reheater, "in1", label="htf_reheater_in")
        self.htf_reheater_out = Connection(
            self.reheater, "out1", self.htf_sink_reheater, "in1", label="htf_reheater_out"
        )
        self.nw.add_conns(
            self.htf_in, self.htf_superheater_in, self.htf_superheater_out, self.htf_boiler_out,
            self.htf_preheater_out, self.htf_reheater_in, self.htf_reheater_out,
        )

        # water in the steam generator
        self.feedwater = Connection(self.cycle_closer, "out1", self.oil_preheater, "in2", label="feedwater")
        self.preheater_out = Connection(self.oil_preheater, "out2", self.boiler, "in2", label="preheater_out")
        self.boiler_out = Connection(self.boiler, "out2", self.superheater, "in2", label="boiler_out")
        self.nw.add_conns(self.feedwater, self.preheater_out, self.boiler_out)

        # steam through the turbine and the reheater
        self.main_steam = Connection(self.superheater, "out2", self.leak_splitter_1, "in1", label="main_steam")
        self.hp_valve_in = Connection(self.leak_splitter_1, "out1", self.hp_valve, "in1", label="hp_valve_in")
        self.hp_turbine_1_in = Connection(self.hp_valve, "out1", self.hp_turbine_1, "in1", label="hp_turbine_1_in")
        self.hp_turbine_1_out = Connection(
            self.hp_turbine_1, "out1", self.hp_splitter_1, "in1", label="hp_turbine_1_out"
        )
        self.hp_turbine_2_in = Connection(self.hp_splitter_1, "out1", self.hp_turbine_2, "in1", label="hp_turbine_2_in")
        self.hp_exhaust = Connection(self.hp_turbine_2, "out1", self.hp_splitter_2, "in1", label="hp_exhaust")
        self.cold_reheat = Connection(self.hp_splitter_2, "out1", self.reheater, "in2", label="cold_reheat")
        self.hot_reheat = Connection(self.reheater, "out2", self.leak_splitter_2, "in1", label="hot_reheat")
        self.lp_turbine_1_in = Connection(
            self.leak_splitter_2, "out1", self.lp_turbine_1, "in1", label="lp_turbine_1_in"
        )
        self.lp_turbine_1_out = Connection(
            self.lp_turbine_1, "out1", self.lp_splitter_1, "in1", label="lp_turbine_1_out"
        )
        self.lp_turbine_2_in = Connection(self.lp_splitter_1, "out1", self.lp_turbine_2, "in1", label="lp_turbine_2_in")
        self.lp_turbine_2_out = Connection(
            self.lp_turbine_2, "out1", self.lp_splitter_2, "in1", label="lp_turbine_2_out"
        )
        self.lp_turbine_3_in = Connection(self.lp_splitter_2, "out1", self.lp_turbine_3, "in1", label="lp_turbine_3_in")
        self.lp_turbine_3_out = Connection(
            self.lp_turbine_3, "out1", self.lp_splitter_3, "in1", label="lp_turbine_3_out"
        )
        self.lp_turbine_4_in = Connection(self.lp_splitter_3, "out1", self.lp_turbine_4, "in1", label="lp_turbine_4_in")
        self.lp_turbine_4_out = Connection(
            self.lp_turbine_4, "out1", self.lp_splitter_4, "in1", label="lp_turbine_4_out"
        )
        self.lp_turbine_5_in = Connection(self.lp_splitter_4, "out1", self.lp_turbine_5, "in1", label="lp_turbine_5_in")
        self.nw.add_conns(
            self.main_steam, self.hp_valve_in, self.hp_turbine_1_in, self.hp_turbine_1_out,
            self.hp_turbine_2_in, self.hp_exhaust, self.cold_reheat, self.hot_reheat,
            self.lp_turbine_1_in, self.lp_turbine_1_out, self.lp_turbine_2_in, self.lp_turbine_2_out,
            self.lp_turbine_3_in, self.lp_turbine_3_out, self.lp_turbine_4_in, self.lp_turbine_4_out,
            self.lp_turbine_5_in,
        )

        # condensate from the turbine exhaust through the LP preheaters
        self.exhaust = Connection(self.lp_turbine_5, "out1", self.condenser_merge, "in1", label="exhaust")
        self.condenser_in = Connection(self.condenser_merge, "out1", self.condenser, "in1", label="condenser_in")
        self.condensate = Connection(self.condenser, "out1", self.condensate_pump, "in1", label="condensate")
        self.condensate_pump_out = Connection(
            self.condensate_pump, "out1", self.lp_preheater_1, "in2", label="condensate_pump_out"
        )
        self.lp_preheater_1_out = Connection(
            self.lp_preheater_1, "out2", self.lp_preheater_2, "in2", label="lp_preheater_1_out"
        )
        self.lp_preheater_2_out = Connection(
            self.lp_preheater_2, "out2", self.lp_preheater_3, "in2", label="lp_preheater_2_out"
        )
        self.nw.add_conns(
            self.exhaust, self.condenser_in, self.condensate, self.condensate_pump_out,
            self.lp_preheater_1_out, self.lp_preheater_2_out,
        )

        # cooling water
        self.cooling_water_in = Connection(
            self.cooling_water_source, "out1", self.condenser, "in2", label="cooling_water_in"
        )
        self.cooling_water_out = Connection(
            self.condenser, "out2", self.cooling_water_sink, "in1", label="cooling_water_out"
        )
        self.nw.add_conns(self.cooling_water_in, self.cooling_water_out)

        # LP extraction 2 to preheater 3, its drain to preheater 2
        self.lp_bleed_2 = Connection(self.lp_splitter_2, "out2", self.lp_preheater_3, "in1", label="lp_bleed_2")
        self.lp_drain_3 = Connection(self.lp_preheater_3, "out1", self.lp_drain_valve_3, "in1", label="lp_drain_3")
        self.lp_drain_3_throttled = Connection(
            self.lp_drain_valve_3, "out1", self.lp_merge_2, "in2", label="lp_drain_3_throttled"
        )
        # LP extraction 3 to preheater 2, its drain to preheater 1
        self.lp_bleed_3 = Connection(self.lp_splitter_3, "out2", self.lp_merge_2, "in1", label="lp_bleed_3")
        self.lp_preheater_2_in = Connection(
            self.lp_merge_2, "out1", self.lp_preheater_2, "in1", label="lp_preheater_2_in"
        )
        self.lp_drain_2 = Connection(self.lp_preheater_2, "out1", self.lp_drain_valve_2, "in1", label="lp_drain_2")
        self.lp_drain_2_throttled = Connection(
            self.lp_drain_valve_2, "out1", self.lp_merge_1, "in2", label="lp_drain_2_throttled"
        )
        # LP extraction 4 and leakage 2 to preheater 1, its drain to the
        # condenser
        self.lp_bleed_4 = Connection(self.lp_splitter_4, "out2", self.lp_steam_merge_1, "in1", label="lp_bleed_4")
        self.leak_2 = Connection(self.leak_splitter_2, "out2", self.leak_valve_2, "in1", label="leak_2")
        self.leak_2_throttled = Connection(
            self.leak_valve_2, "out1", self.lp_steam_merge_1, "in2", label="leak_2_throttled"
        )
        self.lp_preheater_1_steam = Connection(
            self.lp_steam_merge_1, "out1", self.lp_merge_1, "in1", label="lp_preheater_1_steam"
        )
        self.lp_preheater_1_in = Connection(
            self.lp_merge_1, "out1", self.lp_preheater_1, "in1", label="lp_preheater_1_in"
        )
        self.lp_drain_1 = Connection(self.lp_preheater_1, "out1", self.lp_drain_valve_1, "in1", label="lp_drain_1")
        self.lp_drain_1_throttled = Connection(
            self.lp_drain_valve_1, "out1", self.condenser_merge, "in2", label="lp_drain_1_throttled"
        )
        self.nw.add_conns(
            self.lp_bleed_2, self.lp_drain_3, self.lp_drain_3_throttled, self.lp_bleed_3,
            self.lp_preheater_2_in, self.lp_drain_2, self.lp_drain_2_throttled, self.lp_bleed_4,
            self.leak_2, self.leak_2_throttled, self.lp_preheater_1_steam, self.lp_preheater_1_in,
            self.lp_drain_1, self.lp_drain_1_throttled,
        )

        # feedwater from LP preheater 3 through tank, feed pump and HP
        # preheaters
        self.lp_preheater_3_out = Connection(
            self.lp_preheater_3, "out2", self.feed_tank, "in1", label="lp_preheater_3_out"
        )
        self.tank_out = Connection(self.feed_tank, "out1", self.feed_pump, "in1", label="tank_out")
        self.feed_pump_out = Connection(self.feed_pump, "out1", self.hp_preheater_1, "in2", label="feed_pump_out")
        self.hp_preheater_1_out = Connection(
            self.hp_preheater_1, "out2", self.hp_preheater_2, "in2", label="hp_preheater_1_out"
        )
        self.hp_preheater_2_out = Connection(
            self.hp_preheater_2, "out2", self.cycle_closer, "in1", label="hp_preheater_2_out"
        )
        self.nw.add_conns(
            self.lp_preheater_3_out, self.tank_out, self.feed_pump_out, self.hp_preheater_1_out,
            self.hp_preheater_2_out,
        )

        # HP extraction 1 to preheater 2, its drain to preheater 1
        self.hp_bleed_1 = Connection(self.hp_splitter_1, "out2", self.hp_preheater_2, "in1", label="hp_bleed_1")
        self.hp_drain_2 = Connection(self.hp_preheater_2, "out1", self.hp_drain_valve_2, "in1", label="hp_drain_2")
        self.hp_drain_2_throttled = Connection(
            self.hp_drain_valve_2, "out1", self.hp_merge, "in2", label="hp_drain_2_throttled"
        )
        # HP extraction 2 to preheater 1, its drain to the tank
        self.hp_bleed_2 = Connection(self.hp_splitter_2, "out2", self.hp_merge, "in1", label="hp_bleed_2")
        self.hp_preheater_1_in = Connection(
            self.hp_merge, "out1", self.hp_preheater_1, "in1", label="hp_preheater_1_in"
        )
        self.hp_drain_1 = Connection(self.hp_preheater_1, "out1", self.hp_drain_valve_1, "in1", label="hp_drain_1")
        self.hp_drain_1_throttled = Connection(
            self.hp_drain_valve_1, "out1", self.tank_merge, "in2", label="hp_drain_1_throttled"
        )
        # LP extraction 1 and leakage 1 to the tank
        self.lp_bleed_1 = Connection(self.lp_splitter_1, "out2", self.tank_steam_merge, "in1", label="lp_bleed_1")
        self.leak_1 = Connection(self.leak_splitter_1, "out2", self.leak_valve_1, "in1", label="leak_1")
        self.leak_1_throttled = Connection(
            self.leak_valve_1, "out1", self.tank_steam_merge, "in2", label="leak_1_throttled"
        )
        self.tank_steam = Connection(self.tank_steam_merge, "out1", self.tank_merge, "in1", label="tank_steam")
        self.tank_hot_in = Connection(self.tank_merge, "out1", self.tank_valve, "in1", label="tank_hot_in")
        self.tank_hot_throttled = Connection(self.tank_valve, "out1", self.feed_tank, "in2", label="tank_hot_throttled")
        self.nw.add_conns(
            self.hp_bleed_1, self.hp_drain_2, self.hp_drain_2_throttled, self.hp_bleed_2,
            self.hp_preheater_1_in, self.hp_drain_1, self.hp_drain_1_throttled, self.lp_bleed_1,
            self.leak_1, self.leak_1_throttled, self.tank_steam, self.tank_hot_in,
            self.tank_hot_throttled,
        )

        self.set_specifications()

    def set_specifications(self):
        """Design case: 100 % solar load with the states of Fig. 4 and the
        stage efficiencies and extraction pressures of Table 3."""
        design = STREAMS.loc["VP4"]
        stages = TURBINE_DESIGN

        # heat transfer fluid: no pressure drop on the oil side
        self.htf_in.set_attr(
            fluid={HTF: 1}, fluid_engines={HTF: IncompressibleFluidWrapper},
            fluid_wrapper_kwargs={HTF: htf_properties()},
            T=design.loc["htf_in", "T"], p=design.loc["htf_in", "p"]
        )
        self.superheater.set_attr(pr1=1)
        self.boiler.set_attr(pr1=1, pr2=1)
        self.oil_preheater.set_attr(pr1=1)
        self.reheater.set_attr(pr1=1)
        self.htf_preheater_out.set_attr(T=design.loc["htf_preheater_out", "T"])
        self.htf_reheater_out.set_attr(T=design.loc["htf_reheater_out", "T"])

        # steam generator
        self.feedwater.set_attr(fluid=WATER)
        self.preheater_out.set_attr(T=design.loc["preheater_out", "T"], p=design.loc["preheater_out", "p"])
        self.boiler_out.set_attr(x=1)
        self.main_steam.set_attr(
            T=design.loc["main_steam", "T"], p=design.loc["main_steam", "p"],
            m=design.loc["main_steam", "m"]
        )

        # turbine
        self.leak_1.set_attr(m=design.loc["leak_1", "m"])
        self.leak_2.set_attr(m=design.loc["leak_2", "m"])
        self.hp_valve.set_attr(pr=1)
        self.hp_turbine_1.set_attr(eta_s=stages.loc["hp_turbine_1", "eta_s"])
        self.hp_turbine_2.set_attr(eta_s=stages.loc["hp_turbine_2", "eta_s"])
        self.lp_turbine_1.set_attr(eta_s=stages.loc["lp_turbine_1", "eta_s"])
        self.lp_turbine_2.set_attr(eta_s=stages.loc["lp_turbine_2", "eta_s"])
        self.lp_turbine_3.set_attr(eta_s=stages.loc["lp_turbine_3", "eta_s"])
        self.lp_turbine_4.set_attr(eta_s=stages.loc["lp_turbine_4", "eta_s"])
        self.lp_turbine_5.set_attr(eta_s=stages.loc["lp_turbine_5", "eta_s"])
        self.hp_turbine_1_out.set_attr(p=stages.loc["hp_turbine_1", "p_out"])
        self.hp_exhaust.set_attr(p=stages.loc["hp_turbine_2", "p_out"])
        self.hot_reheat.set_attr(T=design.loc["hot_reheat", "T"], p=design.loc["hot_reheat", "p"])
        self.lp_turbine_1_out.set_attr(p=stages.loc["lp_turbine_1", "p_out"])
        self.lp_turbine_2_out.set_attr(p=stages.loc["lp_turbine_2", "p_out"])
        self.lp_turbine_3_out.set_attr(p=stages.loc["lp_turbine_3", "p_out"])
        self.lp_turbine_4_out.set_attr(p=stages.loc["lp_turbine_4", "p_out"])
        self.exhaust.set_attr(p=stages.loc["lp_turbine_5", "p_out"])

        # condenser and LP preheaters: drains saturated at the temperature
        # of the figure
        self.condenser.set_attr(pr1=1, pr2=1)
        self.condensate.set_attr(x=0)
        self.cooling_water_in.set_attr(
            fluid=WATER, T=design.loc["cooling_water_in", "T"], p=3,
            m=design.loc["cooling_water_in", "m"]
        )
        self.condensate_pump_out.set_attr(
            T=design.loc["condensate_pump_out", "T"], p=design.loc["condensate_pump_out", "p"]
        )
        self.lp_preheater_1_out.set_attr(
            T=design.loc["lp_preheater_1_out", "T"], p=design.loc["lp_preheater_1_out", "p"]
        )
        self.lp_preheater_2_out.set_attr(
            T=design.loc["lp_preheater_2_out", "T"], p=design.loc["lp_preheater_2_out", "p"]
        )
        self.lp_preheater_3_out.set_attr(T=design.loc["lp_preheater_3_out", "T"])
        self.lp_drain_1.set_attr(x=0, T=design.loc["lp_drain_1", "T"])
        self.lp_drain_2.set_attr(x=0, T=design.loc["lp_drain_2", "T"])
        self.lp_drain_3.set_attr(x=0, T=design.loc["lp_drain_3", "T"])

        # feedwater tank, feed pump and HP preheaters
        self.tank_hot_throttled.set_attr(p=design.loc["tank_out", "p"])
        self.tank_out.set_attr(x=0)
        self.feed_pump_out.set_attr(T=design.loc["feed_pump_out", "T"], p=design.loc["feed_pump_out", "p"])
        self.hp_preheater_1_out.set_attr(
            T=design.loc["hp_preheater_1_out", "T"], p=design.loc["hp_preheater_1_out", "p"]
        )
        self.hp_preheater_2_out.set_attr(T=design.loc["feedwater", "T"], p=design.loc["feedwater", "p"])
        self.hp_drain_1.set_attr(x=0, T=design.loc["hp_drain_1", "T"])
        self.hp_drain_2.set_attr(x=0, T=design.loc["hp_drain_2", "T"])

    # -- design values --------------------------------------------------------

    def store_design(self):
        """Design values the part-load equations refer to."""
        # turbine stages
        self.hp_turbine_1_design = stage_design(self.hp_turbine_1)
        self.hp_turbine_2_design = stage_design(self.hp_turbine_2)
        self.lp_turbine_1_design = stage_design(self.lp_turbine_1)
        self.lp_turbine_2_design = stage_design(self.lp_turbine_2)
        self.lp_turbine_3_design = stage_design(self.lp_turbine_3)
        self.lp_turbine_4_design = stage_design(self.lp_turbine_4)
        self.lp_turbine_5_design = stage_design(self.lp_turbine_5)

        # heat exchangers, the boiler with two zones
        self.oil_preheater_design = heat_transfer_design(self.oil_preheater, terminal_UA(self.oil_preheater))
        self.superheater_design = heat_transfer_design(self.superheater, terminal_UA(self.superheater))
        self.reheater_design = heat_transfer_design(self.reheater, terminal_UA(self.reheater))
        self.hp_preheater_1_design = heat_transfer_design(self.hp_preheater_1, terminal_UA(self.hp_preheater_1))
        self.hp_preheater_2_design = heat_transfer_design(self.hp_preheater_2, terminal_UA(self.hp_preheater_2))
        self.lp_preheater_1_design = heat_transfer_design(self.lp_preheater_1, terminal_UA(self.lp_preheater_1))
        self.lp_preheater_2_design = heat_transfer_design(self.lp_preheater_2, terminal_UA(self.lp_preheater_2))
        self.lp_preheater_3_design = heat_transfer_design(self.lp_preheater_3, terminal_UA(self.lp_preheater_3))
        self.condenser_design = heat_transfer_design(self.condenser, terminal_UA(self.condenser))
        self.boiler_design = heat_transfer_design(self.boiler, two_zone_UA(*terminals(self.boiler)))

        # pressure drops: water and steam in the heat exchangers on the heat
        # transfer fluid (side 2), water (side 2) and steam (side 1) in the
        # preheaters, tank inlet valve
        self.oil_preheater_dp2_design = pressure_drop_design(self.oil_preheater, 2)
        self.superheater_dp2_design = pressure_drop_design(self.superheater, 2)
        self.reheater_dp2_design = pressure_drop_design(self.reheater, 2)
        self.hp_preheater_1_dp2_design = pressure_drop_design(self.hp_preheater_1, 2)
        self.hp_preheater_2_dp2_design = pressure_drop_design(self.hp_preheater_2, 2)
        self.lp_preheater_1_dp2_design = pressure_drop_design(self.lp_preheater_1, 2)
        self.lp_preheater_2_dp2_design = pressure_drop_design(self.lp_preheater_2, 2)
        self.lp_preheater_3_dp2_design = pressure_drop_design(self.lp_preheater_3, 2)
        self.hp_preheater_1_dp1_design = pressure_drop_design(self.hp_preheater_1, 1)
        self.hp_preheater_2_dp1_design = pressure_drop_design(self.hp_preheater_2, 1)
        self.lp_preheater_1_dp1_design = pressure_drop_design(self.lp_preheater_1, 1)
        self.lp_preheater_2_dp1_design = pressure_drop_design(self.lp_preheater_2, 1)
        self.lp_preheater_3_dp1_design = pressure_drop_design(self.lp_preheater_3, 1)
        self.tank_valve_dp_design = pressure_drop_design(self.tank_valve)

        # pumps
        self.condensate_pump_design = pump_design(self.condensate_pump)
        self.feed_pump_design = pump_design(self.feed_pump)

    # -- part load ------------------------------------------------------------

    def set_part_load_specifications(self):
        """Replace the design specifications by the part-load equations of
        the report. Requires :py:meth:`store_design`."""
        # turbine: Eq. 17 and Eq. 16 instead of outlet pressures and
        # efficiencies, the valve in front of the HP turbine is free
        self.hp_valve.set_attr(pr=None)
        self.hp_turbine_1.set_attr(eta_s=None)
        self.hp_turbine_2.set_attr(eta_s=None)
        self.lp_turbine_1.set_attr(eta_s=None)
        self.lp_turbine_2.set_attr(eta_s=None)
        self.lp_turbine_3.set_attr(eta_s=None)
        self.lp_turbine_4.set_attr(eta_s=None)
        self.lp_turbine_5.set_attr(eta_s=None)
        self.hp_turbine_1_out.set_attr(p=None)
        self.hp_exhaust.set_attr(p=None)
        self.lp_turbine_1_out.set_attr(p=None)
        self.lp_turbine_2_out.set_attr(p=None)
        self.lp_turbine_3_out.set_attr(p=None)
        self.lp_turbine_4_out.set_attr(p=None)
        self.exhaust.set_attr(p=None)
        self.nw.add_ude(
            stodola_equation(self.hp_turbine_1, self.hp_turbine_1_design),
            stodola_equation(self.hp_turbine_2, self.hp_turbine_2_design),
            stodola_equation(self.lp_turbine_1, self.lp_turbine_1_design),
            stodola_equation(self.lp_turbine_2, self.lp_turbine_2_design),
            stodola_equation(self.lp_turbine_3, self.lp_turbine_3_design),
            stodola_equation(self.lp_turbine_4, self.lp_turbine_4_design),
            stodola_equation(self.lp_turbine_5, self.lp_turbine_5_design),
        )
        self.nw.add_ude(
            stage_efficiency_equation(self.hp_turbine_1, self.hp_turbine_1_design),
            stage_efficiency_equation(self.hp_turbine_2, self.hp_turbine_2_design),
            stage_efficiency_equation(self.lp_turbine_1, self.lp_turbine_1_design),
            stage_efficiency_equation(self.lp_turbine_2, self.lp_turbine_2_design),
            stage_efficiency_equation(self.lp_turbine_3, self.lp_turbine_3_design),
            stage_efficiency_equation(self.lp_turbine_4, self.lp_turbine_4_design),
            stage_efficiency_equation(self.lp_turbine_5, self.lp_turbine_5_design),
        )

        # heat exchangers: Eq. 19 instead of outlet temperatures, the hot
        # reheat temperature follows the main steam temperature
        self.main_steam.set_attr(T=None, m=None)
        self.hot_reheat.set_attr(T=Ref(self.main_steam, 1, 0), p=None)
        self.preheater_out.set_attr(T=None, p=None)
        self.htf_preheater_out.set_attr(T=None)
        self.htf_reheater_out.set_attr(T=None)
        self.lp_preheater_1_out.set_attr(T=None, p=None)
        self.lp_preheater_2_out.set_attr(T=None, p=None)
        self.lp_preheater_3_out.set_attr(T=None)
        self.hp_preheater_1_out.set_attr(T=None, p=None)
        self.hp_preheater_2_out.set_attr(T=None, p=None)
        self.nw.add_ude(
            heat_transfer_equation(self.oil_preheater, self.oil_preheater_design),
            heat_transfer_equation(self.superheater, self.superheater_design),
            heat_transfer_equation(self.reheater, self.reheater_design),
            heat_transfer_equation(self.hp_preheater_1, self.hp_preheater_1_design),
            heat_transfer_equation(self.hp_preheater_2, self.hp_preheater_2_design),
            heat_transfer_equation(self.lp_preheater_1, self.lp_preheater_1_design),
            heat_transfer_equation(self.lp_preheater_2, self.lp_preheater_2_design),
            heat_transfer_equation(self.lp_preheater_3, self.lp_preheater_3_design),
            heat_transfer_equation(self.condenser, self.condenser_design),
            boiler_equation(self.boiler, self.boiler_design),
        )

        # pressure drops: Eq. 18 instead of pressures, drains stay saturated
        self.lp_drain_1.set_attr(T=None)
        self.lp_drain_2.set_attr(T=None)
        self.lp_drain_3.set_attr(T=None)
        self.hp_drain_1.set_attr(T=None)
        self.hp_drain_2.set_attr(T=None)
        self.tank_hot_throttled.set_attr(p=None)
        self.nw.add_ude(
            pressure_drop_equation(self.oil_preheater, 2, self.oil_preheater_dp2_design),
            pressure_drop_equation(self.superheater, 2, self.superheater_dp2_design),
            pressure_drop_equation(self.reheater, 2, self.reheater_dp2_design),
            pressure_drop_equation(self.hp_preheater_1, 2, self.hp_preheater_1_dp2_design),
            pressure_drop_equation(self.hp_preheater_2, 2, self.hp_preheater_2_dp2_design),
            pressure_drop_equation(self.lp_preheater_1, 2, self.lp_preheater_1_dp2_design),
            pressure_drop_equation(self.lp_preheater_2, 2, self.lp_preheater_2_dp2_design),
            pressure_drop_equation(self.lp_preheater_3, 2, self.lp_preheater_3_dp2_design),
            pressure_drop_equation(self.hp_preheater_1, 1, self.hp_preheater_1_dp1_design),
            pressure_drop_equation(self.hp_preheater_2, 1, self.hp_preheater_2_dp1_design),
            pressure_drop_equation(self.lp_preheater_1, 1, self.lp_preheater_1_dp1_design),
            pressure_drop_equation(self.lp_preheater_2, 1, self.lp_preheater_2_dp1_design),
            pressure_drop_equation(self.lp_preheater_3, 1, self.lp_preheater_3_dp1_design),
            pressure_drop_equation(self.tank_valve, 1, self.tank_valve_dp_design),
        )

        # pumps: Eq. 20 instead of outlet states
        self.condensate_pump_out.set_attr(T=None, p=None)
        self.feed_pump_out.set_attr(T=None, p=None)
        self.nw.add_ude(
            pump_efficiency_equation(self.condensate_pump, self.condensate_pump_design),
            pump_efficiency_equation(self.feed_pump, self.feed_pump_design),
        )

        # load: gross electric power instead of the main steam flow, the
        # connections are the inlet and outlet of every stage
        self.shaft_power_target = UserDefinedEquation(
            "shaft power", shaft_power_func, shaft_power_dependents,
            conns=[
                self.hp_turbine_1_in, self.hp_turbine_1_out, self.hp_turbine_2_in, self.hp_exhaust,
                self.lp_turbine_1_in, self.lp_turbine_1_out, self.lp_turbine_2_in, self.lp_turbine_2_out,
                self.lp_turbine_3_in, self.lp_turbine_3_out, self.lp_turbine_4_in, self.lp_turbine_4_out,
                self.lp_turbine_5_in, self.exhaust,
            ],
            params={"P": self.shaft_power() * 1e3}, infer_composition=False
        )
        self.nw.add_ude(self.shaft_power_target)

    def set_electric_power(self, P_el):
        """Gross electric power in kW (part-load specifications only)."""
        self.shaft_power_target.params["P"] = P_el / ETA_GENERATOR * 1e3

    def set_operating_point(self, point):
        """Boundary conditions of a part-load heat balance of the report:
        gross electric power, cooling water and the leakage flows."""
        streams = STREAMS.loc[point]
        self.set_electric_power(POWER.loc[point, "P_el"])
        self.cooling_water_in.set_attr(
            T=streams.loc["cooling_water_in", "T"], m=streams.loc["cooling_water_in", "m"]
        )
        self.htf_in.set_attr(T=streams.loc["htf_in", "T"])
        self.leak_1.set_attr(m=streams.loc["leak_1", "m"])
        self.leak_2.set_attr(m=streams.loc["leak_2", "m"])

    # -- results --------------------------------------------------------------

    def shaft_power(self):
        """Shaft power of all turbine stages in kW."""
        return -(
            self.hp_turbine_1.P.val + self.hp_turbine_2.P.val + self.lp_turbine_1.P.val
            + self.lp_turbine_2.P.val + self.lp_turbine_3.P.val + self.lp_turbine_4.P.val
            + self.lp_turbine_5.P.val
        )

    def water_streams(self):
        """Water and steam streams of the heat balances of the report in
        the order of :code:`reference_segs.STREAMS`."""
        return [
            self.feedwater, self.preheater_out, self.boiler_out, self.main_steam, self.leak_1,
            self.hp_bleed_1, self.hp_exhaust, self.hp_bleed_2, self.cold_reheat, self.hot_reheat,
            self.leak_2, self.lp_bleed_1, self.tank_steam, self.lp_bleed_2, self.lp_bleed_3,
            self.lp_bleed_4, self.lp_preheater_1_steam, self.exhaust, self.condensate,
            self.condensate_pump_out, self.lp_preheater_1_out, self.lp_preheater_2_out,
            self.lp_preheater_3_out, self.tank_out, self.feed_pump_out, self.hp_preheater_1_out,
            self.hp_drain_2, self.hp_drain_1, self.lp_drain_3, self.lp_drain_2, self.lp_drain_1,
        ]

    def stream_table(self):
        """Streams of the heat balances of the report, the label of a
        connection is its stream name in the reference."""
        streams = self.water_streams() + [
            self.htf_in, self.htf_superheater_out, self.htf_boiler_out, self.htf_preheater_out,
            self.htf_reheater_out, self.cooling_water_in, self.cooling_water_out,
        ]
        rows = [(c.label, c.m.val, c.p.val, c.T.val) for c in streams]
        return pd.DataFrame(rows, columns=["stream", "m", "p", "T"]).set_index("stream")

    def heat_transfer_capabilities(self):
        """UA in kW/K as defined in the report (Table 3)."""
        return pd.Series({
            "oil_preheater": terminal_UA(self.oil_preheater) / 1e3,
            "superheater": terminal_UA(self.superheater) / 1e3,
            "reheater": terminal_UA(self.reheater) / 1e3,
            "hp_preheater_1": terminal_UA(self.hp_preheater_1) / 1e3,
            "hp_preheater_2": terminal_UA(self.hp_preheater_2) / 1e3,
            "lp_preheater_1": terminal_UA(self.lp_preheater_1) / 1e3,
            "lp_preheater_2": terminal_UA(self.lp_preheater_2) / 1e3,
            "lp_preheater_3": terminal_UA(self.lp_preheater_3) / 1e3,
            "condenser": terminal_UA(self.condenser) / 1e3,
            "boiler": two_zone_UA(*terminals(self.boiler)) / 1e3,
        }, name="UA")

    def results(self, point):
        """Results in the long format of the reference, index (table,
        point, item, quantity)."""
        streams = self.stream_table().melt(ignore_index=False, var_name="quantity").reset_index()
        rows = [("stream", point, row.stream, row.quantity, row.value) for row in streams.itertuples()]
        rows.append(("power", point, "turbine", "P_shaft", self.shaft_power()))
        rows += [
            ("heat_exchanger", point, name, "UA", value)
            for name, value in self.heat_transfer_capabilities().items()
        ]
        table = pd.DataFrame(rows, columns=["table", "point", "item", "quantity", "value"])
        return table.set_index(["table", "point", "item", "quantity"])["value"]

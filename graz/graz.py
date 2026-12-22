"""Graz Cycle (S-Graz Cycle) after Sanz et al. (2005): oxy-fuel cycle with
a high temperature turbine on a steam / CO2 working fluid, a heat recovery
steam generator, a recycle of the working fluid to the combustor and a
condensing low pressure turbine.

Topology of Fig. 8 of the paper:

- Gas loop: natural gas, oxygen, the recycled working fluid and steam from
  the high pressure turbine (HPT) enter the combustor. The high temperature
  turbine (HTT) has three sections, the first two are cooled with steam: half
  of the cooling steam of a section is mixed at its inlet, half at its
  outlet. The exhaust heats the superheater, the evaporator and the second
  economizer. Behind them 55 % of the flow are compressed by C1 and C2 (with
  an intercooler that superheats the steam) back to the combustor, after
  heating the first economizer.
- Low pressure part: the rest is expanded in the low pressure turbine (LPT)
  to the condenser, where water condenses from the mixture. The gas phase
  (CO2 with the remaining steam) is compressed to 1 bar by C3 and C4 with a
  cooler and a water separator between them.
- Water: the condensate (less the combustion water) is preheated by a bleed
  of the working fluid, deaerated, pumped, evaporated in the once-through
  steam generator and expanded in the HPT to the combustor pressure. A part
  of the cooling steam is expanded further in a small turbine.

The composition of the working fluid is a result: it follows from the
combustion and the mixing of the streams. The working fluid is an ideal
mixture of real fluids, water condenses from it at its partial pressure
(the functions of the mixing rule :code:`ideal-cond`, registered here with a
bracketed temperature inversion). The water content of the gas phase behind
a separator is that of saturation, it is set from the previous solution
(:py:meth:`GrazCycle.solve_separators`).

Specifications of the design (Table 1 and Fig. 8):

- fuel: composition, mass flow, temperature and pressure; oxygen:
  composition and temperature,
- combustor: pressure ratio, heat loss, oxygen excess and outlet
  temperature,
- isentropic efficiency of every turbine, compressor and pump,
- outlet pressure of the three HTT sections, cooling steam of the sections
  1 and 2 per combustor outlet flow, half of it to the inlet of the section,
- steam generator: no pressure loss on the gas side of superheater,
  evaporator and economizer 1, pressure and temperature of the gas behind
  it, temperature difference at the hot end of the superheater and at the
  cold end of the evaporator, saturated liquid at the evaporator inlet and
  saturated steam at its outlet, pressure of the water behind every heat
  exchanger and at the HPT inlet,
- recycle: outlet pressure of C1 and C2, pressure and temperature at the
  C2 inlet,
- low pressure part: condenser pressure and temperature without pressure
  loss, outlet pressure of C3, pressure and temperature behind the CO2
  cooler,
- preheater: pressure and temperature of the bleed behind it, temperature of
  the water behind it, no pressure loss on the water side,
- separators: pure water as liquid, saturation water content of the gas.

The design is solved in two steps (:py:meth:`GrazCycle.solve`): first with
the flows of oxygen, recycle and feed water of Fig. 8 in place of oxygen
excess, combustor outlet temperature and evaporator temperature difference,
then with these specifications.

Part load after Mitterrutzner et al. (2022), control strategy S3
(:py:meth:`GrazCycle2022.set_part_load_specifications`): the pressures
follow from choked nozzles of the HTT sections and the Stodola law of HPT
and LPT, the heat exchangers of the steam generator and the intercooler keep
their heat transfer capability (scaled with the mass flow), the efficiencies
of steam turbines and compressors and the pressure losses depend on the
mass flow. The bleed and the deaerator follow the pressure behind the steam
generator, the preheated water keeps its subcooling.
"""
import math

import pandas as pd
from CoolProp.CoolProp import PropsSI
from scipy.interpolate import CubicSpline
from scipy.optimize import brentq

from tespy.components import Compressor
from tespy.components import DiabaticCombustionChamber
from tespy.components import HeatExchanger
from tespy.components import Merge
from tespy.components import Pump
from tespy.components import Separator
from tespy.components import SimpleHeatExchanger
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
from tespy.tools.fluid_properties.helpers import get_mixture_temperature_range
from tespy.tools.fluid_properties.helpers import inverse_temperature_mixture
from tespy.tools.fluid_properties.mixtures import MIXING_RULES
from tespy.tools.fluid_properties.mixtures import h_mix_pT_ideal_cond
from tespy.tools.fluid_properties.mixtures import s_mix_pT_ideal_cond
from tespy.tools.fluid_properties.mixtures import v_mix_pT_ideal_cond
from tespy.tools.fluid_properties.mixtures import viscosity_mix_pT_ideal

WATER = {"water": 1}
GAS_MIXING = "ideal-cond-bracketed"


def mass_fractions(molar):
    """Mass fractions of a molar composition."""
    mass = {name: x * PropsSI("M", name) for name, x in molar.items()}
    total = sum(mass.values())
    return {name: m / total for name, m in mass.items()}


def saturation_water_fraction_pT(p, T, dry):
    """Water mass fraction of a gas phase in equilibrium with liquid water
    at pressure and temperature (SI), :code:`dry` holds the mass fractions
    of the other species."""
    y = PropsSI("P", "T", T, "Q", 0, "water") / p
    moles_dry = sum(x / PropsSI("M", name) for name, x in dry.items())
    mass_water = y / (1 - y) * moles_dry * PropsSI("M", "water")
    return mass_water / (mass_water + sum(dry.values()))


def saturation_water_fraction(conn):
    """Saturation water mass fraction with the dry gas of a connection,
    evaluated 0.02 K below its temperature: enthalpy over temperature has a
    kink at the dew point, a state exactly on it stalls the solver."""
    dry = {name: x for name, x in conn.fluid.val.items() if name != "water" and x > 0}
    return saturation_water_fraction_pT(conn.p.val_SI, conn.T.val_SI - 0.02, dry)


def bracketed_inversion(function):
    """Temperature from pressure and enthalpy or entropy of the condensing
    mixture: Newton inversion of TESPy, checked, with bisection as fallback.
    Enthalpy and entropy have a kink at the dew point, where the Newton
    inversion alone ends at a wrong temperature."""

    def temperature(p, target, fluid_data, T0=None):
        T = inverse_temperature_mixture(p=p, target_value=target, fluid_data=fluid_data, T0=T0, f=function)
        if abs(function(p, T, fluid_data) - target) <= 1e-12 * abs(target):
            return T
        T_min, T_max = get_mixture_temperature_range(fluid_data)

        def residual(T):
            return function(p, T, fluid_data) - target

        if residual(T_min) * residual(T_max) > 0:
            # iterate of the solver outside of the range of the mixture
            return T
        return brentq(residual, T_min, T_max, xtol=1e-12, rtol=1e-14)

    return temperature


MIXING_RULES.register(
    GAS_MIXING,
    h_pT=h_mix_pT_ideal_cond,
    s_pT=s_mix_pT_ideal_cond,
    v_pT=v_mix_pT_ideal_cond,
    viscosity_pT=viscosity_mix_pT_ideal,
    T_ph=bracketed_inversion(h_mix_pT_ideal_cond),
    T_ps=bracketed_inversion(s_mix_pT_ideal_cond),
)


def molar_mass(conn):
    """Molar mass of the mixture of a connection in kg/mol."""
    return 1 / sum(x / PropsSI("M", name) for name, x in conn.fluid.val.items() if x > 0)


def nozzle_number(conn):
    """Choked nozzle number m sqrt(T) / (p sqrt(MW)) of Eq. (7) of
    Mitterrutzner et al. (2022)."""
    return conn.m.val_SI * math.sqrt(conn.calc_T() / molar_mass(conn)) / conn.p.val_SI


def nozzle_func(ude):
    return nozzle_number(ude.conns[0]) / ude.params["design"] - 1


def nozzle_dependents(ude):
    c = ude.conns[0]
    return [c.m, c.p, c.h]


def stodola_number(inl, outl):
    """Mass flow per sqrt((p_in^2 - p_out^2) / T_in), Eq. (3)."""
    return inl.m.val_SI / math.sqrt((inl.p.val_SI ** 2 - outl.p.val_SI ** 2) / inl.calc_T())


def stodola_func(ude):
    return stodola_number(*ude.conns) / ude.params["design"] - 1


def stodola_dependents(ude):
    inl, outl = ude.conns
    return [inl.m, inl.p, inl.h, outl.p]


def steam_turbine_efficiency(flow_ratio):
    """Isentropic efficiency per design value over the mass flow per
    design value, Eq. (4)."""
    x = flow_ratio
    return -1.0176 * x ** 4 + 2.4443 * x ** 3 - 2.1812 * x ** 2 + 1.0535 * x + 0.701


# Eq. (12): cubic spline through three points of efficiency per design value
# over mass flow per design value
compressor_efficiency = CubicSpline([0.1, 1.0, 1.5], [0.5, 1.0, 0.8], bc_type="natural")


class GrazCycle(ModelTemplate):
    """Graz Cycle power plant with the inputs of Sanz et al. (2005),
    Table 1 and Fig. 8."""

    # natural gas in mole fractions, lower heating value in J/kg (p. 2)
    natural_gas = {"CH4": 0.89, "ethane": 0.0811, "CO2": 0.02, "N2": 0.0089}
    lhv = 46465e3
    # oxygen in mole fractions
    oxygen = {"O2": 1}
    m_fuel = 3.087
    oxygen_excess = 1.03
    T_fuel = 150.0
    # pressures in bar
    p_combustor_in = 41.7
    combustor_pr = 0.96
    p_htt_1 = 15.0
    p_htt_2 = 3.0
    p_htt_3 = 1.053
    p_hrsg_out = 1.013
    p_c1_out = 13.7
    p_c2_in = 13.3
    p_condenser = 0.0413
    p_c3_out = 0.25
    p_c4_in = 0.2425
    p_co2_out = 1.0
    p_deaerator = 1.0
    p_feed = 213.0
    p_eco_1 = 209.8
    p_eco_2 = 206.6
    p_evaporator = 201.3
    p_intercooler = 195.3
    p_superheater = 185.1
    p_hpt_in = 180.1
    # temperatures in degC
    T_combustor = 1400.0
    T_hrsg_out = 216.0
    T_c2_in = 396.2
    T_condenser = 18.0
    T_c4_in = 25.0
    T_preheater = 94.0
    T_bleed_out = 28.54
    dT_superheater = 25.0
    dT_evaporator = 5.0
    # cooling steam of the HTT sections 1 and 2 per combustor outlet flow
    cooling_1 = 6.512 / 72.23
    cooling_2 = 3.384 / 72.23
    # isentropic efficiencies
    # HTT sections: the paper gives 90.3 % for the whole turbine including
    # the cooling losses (from a polytropic efficiency of 85.5 %), not the
    # efficiency of a section. 89 % reproduces the printed exhaust
    # temperature of 579 degC with this cooling model.
    eta_htt_1 = 0.89
    eta_htt_2 = 0.89
    eta_htt_3 = 0.89
    eta_hpt = 0.90
    eta_cooling_turbine = 0.90
    eta_lpt = 0.88
    eta_c1 = 0.88
    eta_c2 = 0.88
    eta_c3 = 0.78
    eta_c4 = 0.78
    eta_pump = 0.70
    combustor_heat_loss = 0.0025
    # power balance, Table 1 and Eq. (1)
    eta_mechanical = 0.996
    eta_generator = 0.985
    eta_transformer = 0.9965
    auxiliary_share = 0.0035
    w_oxygen = (900 + 325) * 1e3
    w_co2 = 350e3

    def _parameter_lookup(self):
        return {}

    def _create_network(self):
        self.nw = Network(iterinfo=False)
        self.nw.units.set_defaults(
            temperature="degC", pressure="bar", pressure_difference="bar", enthalpy="kJ/kg",
            power="MW", heat="MW",
        )

        # components of the gas loop
        self.fuel_source = Source("natural gas")
        self.oxygen_source = Source("oxygen")
        self.oxidant_merge = Merge("combustor inlet merge", num_in=3)
        self.combustor = DiabaticCombustionChamber("combustor")
        self.cooling_merge_1a = Merge("HTT1 inlet cooling merge")
        self.htt_1 = Turbine("HTT1")
        self.cooling_merge_1b = Merge("HTT1 outlet cooling merge")
        self.cooling_merge_2a = Merge("HTT2 inlet cooling merge")
        self.htt_2 = Turbine("HTT2")
        self.cooling_merge_2b = Merge("HTT2 outlet cooling merge")
        self.htt_3 = Turbine("HTT3")
        self.superheater = HeatExchanger("superheater")
        self.evaporator = HeatExchanger("evaporator")
        self.economizer_2 = HeatExchanger("economizer 2")
        self.recycle_split = Splitter("recycle splitter")
        self.economizer_1 = HeatExchanger("economizer 1")
        self.c1 = Compressor("C1")
        self.intercooler = HeatExchanger("intercooler")
        self.c2 = Compressor("C2")

        # components of the low pressure part
        self.bleed_split = Splitter("bleed splitter")
        self.lpt = Turbine("LPT")
        self.condenser = SimpleHeatExchanger("condenser")
        self.condenser_separator = Separator("condenser separator")
        self.c3 = Compressor("C3")
        self.co2_cooler = SimpleHeatExchanger("CO2 cooler")
        self.co2_separator = Separator("CO2 separator")
        self.co2_water = Sink("CO2 separator water")
        self.c4 = Compressor("C4")
        self.co2_sink = Sink("CO2")
        self.preheater = HeatExchanger("preheater")
        self.bleed_separator = Separator("bleed separator")
        self.bleed_gas_sink = Sink("bleed gas outlet")

        # components of the water and steam side
        self.condensate_pump = Pump("condensate pump")
        self.water_split = Splitter("water splitter")
        self.water_sink = Sink("water")
        self.deaerator = Merge("deaerator")
        self.feed_pump = Pump("feed pump")
        self.pipe = Valve("HPT pipe")
        self.hpt = Turbine("HPT")
        self.steam_split = Splitter("steam splitter", num_out=3)
        self.cooling_split_1 = Splitter("HTT1 cooling splitter")
        self.cooling_valve_1a = Valve("HTT1 inlet cooling valve")
        self.cooling_valve_1b = Valve("HTT1 outlet cooling valve")
        self.cooling_turbine = Turbine("cooling steam turbine")
        self.cooling_split_2 = Splitter("HTT2 cooling splitter")
        self.cooling_valve_2b = Valve("HTT2 outlet cooling valve")

        # fuel and oxygen
        self.fuel = Connection(self.fuel_source, "out1", self.combustor, "in2", label="fuel")
        self.o2 = Connection(self.oxygen_source, "out1", self.oxidant_merge, "in1", label="oxygen")
        self.nw.add_conns(self.fuel, self.o2)

        # working fluid from the combustor through the HTT sections with their cooling steam merges
        self.oxidant = Connection(self.oxidant_merge, "out1", self.combustor, "in1", label="combustor in")
        self.g1 = Connection(self.combustor, "out1", self.cooling_merge_1a, "in1", label="combustor out")
        self.g1m = Connection(self.cooling_merge_1a, "out1", self.htt_1, "in1", label="HTT1 in")
        self.g2t = Connection(self.htt_1, "out1", self.cooling_merge_1b, "in1", label="HTT1 out")
        self.g2 = Connection(self.cooling_merge_1b, "out1", self.cooling_merge_2a, "in1", label="HTT1 out mixed")
        self.g2m = Connection(self.cooling_merge_2a, "out1", self.htt_2, "in1", label="HTT2 in")
        self.g3t = Connection(self.htt_2, "out1", self.cooling_merge_2b, "in1", label="HTT2 out")
        self.g3 = Connection(self.cooling_merge_2b, "out1", self.htt_3, "in1", label="HTT2 out mixed")
        self.g4 = Connection(self.htt_3, "out1", self.superheater, "in1", label="HTT3 out")
        self.nw.add_conns(
            self.oxidant, self.g1, self.g1m, self.g2t, self.g2, self.g2m, self.g3t, self.g3, self.g4,
        )

        # working fluid through the steam generator
        self.g5 = Connection(self.superheater, "out1", self.evaporator, "in1", label="superheater gas out")
        self.g6 = Connection(self.evaporator, "out1", self.economizer_2, "in1", label="evaporator gas out")
        self.g7 = Connection(self.economizer_2, "out1", self.recycle_split, "in1", label="HRSG out")
        self.nw.add_conns(self.g5, self.g6, self.g7)

        # recycle of the working fluid to the combustor
        self.r1 = Connection(self.recycle_split, "out1", self.economizer_1, "in1", label="recycle")
        self.r2 = Connection(self.economizer_1, "out1", self.c1, "in1", label="C1 in")
        self.r3 = Connection(self.c1, "out1", self.intercooler, "in1", label="C1 out")
        self.r4 = Connection(self.intercooler, "out1", self.c2, "in1", label="C2 in")
        self.r5 = Connection(self.c2, "out1", self.oxidant_merge, "in3", label="C2 out")
        self.nw.add_conns(self.r1, self.r2, self.r3, self.r4, self.r5)

        # water separated behind the CO2 cooler
        self.v3w = Connection(self.co2_separator, "out1", self.co2_water, "in1", label="CO2 separator water")
        self.nw.add_conns(self.v3w)

        # working fluid through the low pressure turbine and the condenser
        self.l1 = Connection(self.recycle_split, "out2", self.bleed_split, "in1", label="to LPT and bleed")
        self.l2 = Connection(self.bleed_split, "out1", self.lpt, "in1", label="LPT in")
        self.l3 = Connection(self.lpt, "out1", self.condenser, "in1", label="LPT out")
        self.l4 = Connection(self.condenser, "out1", self.condenser_separator, "in1", label="condenser out")
        self.nw.add_conns(self.l1, self.l2, self.l3, self.l4)

        # gas phase of the condenser through the CO2 compression
        self.v1 = Connection(self.condenser_separator, "out2", self.c3, "in1", label="C3 in")
        self.v2 = Connection(self.c3, "out1", self.co2_cooler, "in1", label="C3 out")
        self.v3 = Connection(self.co2_cooler, "out1", self.co2_separator, "in1", label="CO2 cooler out")
        self.v4 = Connection(self.co2_separator, "out2", self.c4, "in1", label="C4 in")
        self.v5 = Connection(self.c4, "out1", self.co2_sink, "in1", label="C4 out")
        self.nw.add_conns(self.v1, self.v2, self.v3, self.v4, self.v5)

        # bleed of the working fluid through the preheater
        self.b1 = Connection(self.bleed_split, "out2", self.preheater, "in1", label="bleed")
        self.b2 = Connection(self.preheater, "out1", self.bleed_separator, "in1", label="bleed out")
        self.b3 = Connection(self.bleed_separator, "out2", self.bleed_gas_sink, "in1", label="bleed gas")
        self.nw.add_conns(self.b1, self.b2, self.b3)

        # condensate through the preheater to the deaerator
        self.w1 = Connection(self.condenser_separator, "out1", self.condensate_pump, "in1", label="condensate")
        self.w2 = Connection(self.condensate_pump, "out1", self.water_split, "in1", label="condensate pump out")
        self.w2x = Connection(self.water_split, "out1", self.water_sink, "in1", label="water out")
        self.w3 = Connection(self.water_split, "out2", self.preheater, "in2", label="preheater in")
        self.w4 = Connection(self.preheater, "out2", self.deaerator, "in1", label="preheater out")
        self.w4b = Connection(self.bleed_separator, "out1", self.deaerator, "in2", label="bleed condensate")
        self.nw.add_conns(self.w1, self.w2, self.w2x, self.w3, self.w4, self.w4b)

        # feed water through the steam generator and the HPT
        self.w5 = Connection(self.deaerator, "out1", self.feed_pump, "in1", label="feed pump in")
        self.w6 = Connection(self.feed_pump, "out1", self.economizer_1, "in2", label="feed pump out")
        self.w7 = Connection(self.economizer_1, "out2", self.economizer_2, "in2", label="economizer 1 out")
        self.w8 = Connection(self.economizer_2, "out2", self.evaporator, "in2", label="economizer 2 out")
        self.w9 = Connection(self.evaporator, "out2", self.intercooler, "in2", label="evaporator out")
        self.w10 = Connection(self.intercooler, "out2", self.superheater, "in2", label="intercooler steam out")
        self.w11 = Connection(self.superheater, "out2", self.pipe, "in1", label="superheater out")
        self.w12 = Connection(self.pipe, "out1", self.hpt, "in1", label="HPT in")
        self.w13 = Connection(self.hpt, "out1", self.steam_split, "in1", label="HPT out")
        self.nw.add_conns(
            self.w5, self.w6, self.w7, self.w8, self.w9, self.w10, self.w11, self.w12, self.w13,
        )

        # steam to the combustor and cooling steam of the HTT sections 1 and 2
        self.s1 = Connection(self.steam_split, "out1", self.oxidant_merge, "in2", label="combustor steam")
        self.k1 = Connection(self.steam_split, "out2", self.cooling_split_1, "in1", label="HTT1 cooling")
        self.k1a = Connection(self.cooling_split_1, "out1", self.cooling_valve_1a, "in1", label="HTT1 inlet cooling")
        self.k1am = Connection(
            self.cooling_valve_1a, "out1", self.cooling_merge_1a, "in2", label="HTT1 inlet cooling throttled"
        )
        self.k1b = Connection(self.cooling_split_1, "out2", self.cooling_valve_1b, "in1", label="HTT1 outlet cooling")
        self.k1bm = Connection(
            self.cooling_valve_1b, "out1", self.cooling_merge_1b, "in2", label="HTT1 outlet cooling throttled"
        )
        self.k2 = Connection(self.steam_split, "out3", self.cooling_turbine, "in1", label="cooling turbine in")
        self.k2t = Connection(self.cooling_turbine, "out1", self.cooling_split_2, "in1", label="HTT2 cooling")
        self.k2a = Connection(self.cooling_split_2, "out1", self.cooling_merge_2a, "in2", label="HTT2 inlet cooling")
        self.k2b = Connection(self.cooling_split_2, "out2", self.cooling_valve_2b, "in1", label="HTT2 outlet cooling")
        self.k2bm = Connection(
            self.cooling_valve_2b, "out1", self.cooling_merge_2b, "in2", label="HTT2 outlet cooling throttled"
        )
        self.nw.add_conns(
            self.s1, self.k1, self.k1a, self.k1am, self.k1b, self.k1bm, self.k2, self.k2t, self.k2a,
            self.k2b, self.k2bm,
        )

        self.set_specifications()

    def set_specifications(self):
        # fuel, oxygen and combustor: oxygen excess and outlet temperature are set in the second step of the design
        self.fuel.set_attr(
            fluid=mass_fractions(self.natural_gas), m=self.m_fuel, T=self.T_fuel, p=self.p_combustor_in
        )
        self.o2.set_attr(fluid=mass_fractions(self.oxygen), T=self.T_fuel)
        self.combustor.set_attr(pr=self.combustor_pr, eta=1 - self.combustor_heat_loss)
        self.oxidant.set_attr(mixing_rule=GAS_MIXING)
        self.g1.set_attr(mixing_rule=GAS_MIXING)

        # high temperature turbine
        self.htt_1.set_attr(eta_s=self.eta_htt_1)
        self.htt_2.set_attr(eta_s=self.eta_htt_2)
        self.htt_3.set_attr(eta_s=self.eta_htt_3)
        self.g1m.set_attr(mixing_rule=GAS_MIXING)
        self.g2t.set_attr(mixing_rule=GAS_MIXING, p=self.p_htt_1)
        self.g2.set_attr(mixing_rule=GAS_MIXING)
        self.g2m.set_attr(mixing_rule=GAS_MIXING)
        self.g3t.set_attr(mixing_rule=GAS_MIXING, p=self.p_htt_2)
        self.g3.set_attr(mixing_rule=GAS_MIXING)
        self.g4.set_attr(mixing_rule=GAS_MIXING, p=self.p_htt_3)

        # cooling steam per combustor outlet flow, half of it to the inlet of the section
        self.k1.set_attr(m=Ref(self.g1, self.cooling_1, 0))
        self.k1a.set_attr(m=Ref(self.k1, 0.5, 0))
        self.k2.set_attr(m=Ref(self.g1, self.cooling_2, 0))
        self.k2a.set_attr(m=Ref(self.k2, 0.5, 0))
        self.cooling_turbine.set_attr(eta_s=self.eta_cooling_turbine)

        # heat recovery steam generator, gas side: economizer 2 takes the pressure loss, the temperature difference
        # of the evaporator is set in the second step of the design
        self.superheater.set_attr(pr1=1, ttd_u=self.dT_superheater)
        self.evaporator.set_attr(pr1=1)
        self.g5.set_attr(mixing_rule=GAS_MIXING)
        self.g6.set_attr(mixing_rule=GAS_MIXING)
        self.g7.set_attr(mixing_rule=GAS_MIXING, p=self.p_hrsg_out, T=self.T_hrsg_out)

        # recycle compression: the pressures around the intercooler are given on both sides
        self.economizer_1.set_attr(pr1=1)
        self.r1.set_attr(mixing_rule=GAS_MIXING)
        self.r2.set_attr(mixing_rule=GAS_MIXING)
        self.c1.set_attr(eta_s=self.eta_c1)
        self.r3.set_attr(mixing_rule=GAS_MIXING, p=self.p_c1_out)
        self.r4.set_attr(mixing_rule=GAS_MIXING, p=self.p_c2_in, T=self.T_c2_in)
        self.c2.set_attr(eta_s=self.eta_c2)
        self.r5.set_attr(mixing_rule=GAS_MIXING, p=self.p_combustor_in)

        # low pressure turbine and condenser, first guess of the water content of the gas phase: dry gas is CO2
        self.l1.set_attr(mixing_rule=GAS_MIXING)
        self.l2.set_attr(mixing_rule=GAS_MIXING)
        self.lpt.set_attr(eta_s=self.eta_lpt)
        self.l3.set_attr(mixing_rule=GAS_MIXING, p=self.p_condenser)
        self.condenser.set_attr(pr=1)
        self.l4.set_attr(mixing_rule=GAS_MIXING, T=self.T_condenser)
        self.w1.set_attr(fluid=WATER)
        water_condenser = saturation_water_fraction_pT(self.p_condenser * 1e5, self.T_condenser + 273.15, {"CO2": 1})
        self.v1.set_attr(mixing_rule=GAS_MIXING, fluid={"water": water_condenser})

        # CO2 compression with cooler and separator
        self.c3.set_attr(eta_s=self.eta_c3)
        self.v2.set_attr(mixing_rule=GAS_MIXING, p=self.p_c3_out)
        self.v3.set_attr(mixing_rule=GAS_MIXING, p=self.p_c4_in, T=self.T_c4_in)
        # all species have to be given at this separator outlet
        species = {"CO2", *self.natural_gas, *self.oxygen}
        self.v3w.set_attr(fluid={"water": 1, **{name: 0 for name in species}})
        water_co2_separator = saturation_water_fraction_pT(self.p_c4_in * 1e5, self.T_c4_in + 273.15, {"CO2": 1})
        self.v4.set_attr(mixing_rule=GAS_MIXING, fluid={"water": water_co2_separator})
        self.c4.set_attr(eta_s=self.eta_c4)
        self.v5.set_attr(mixing_rule=GAS_MIXING, p=self.p_co2_out)

        # preheater with the bleed of the working fluid, deaerator
        self.b1.set_attr(mixing_rule=GAS_MIXING)
        self.preheater.set_attr(pr2=1)
        self.b2.set_attr(mixing_rule=GAS_MIXING, p=self.p_deaerator, T=self.T_bleed_out)
        water_bleed = saturation_water_fraction_pT(self.p_deaerator * 1e5, self.T_bleed_out + 273.15, {"CO2": 1})
        self.b3.set_attr(mixing_rule=GAS_MIXING, fluid={"water": water_bleed})
        self.w4b.set_attr(fluid=WATER)
        self.w4.set_attr(T=self.T_preheater)
        self.condensate_pump.set_attr(eta_s=self.eta_pump)

        # steam generator, water side: the feed water flow follows from the evaporator in the second step of the design
        self.feed_pump.set_attr(eta_s=self.eta_pump)
        self.w5.set_attr(fluid=WATER)
        self.w6.set_attr(p=self.p_feed)
        self.w7.set_attr(p=self.p_eco_1)
        self.w8.set_attr(p=self.p_eco_2, x=0)
        self.w9.set_attr(p=self.p_evaporator, x=1)
        self.w10.set_attr(p=self.p_intercooler)
        self.w11.set_attr(p=self.p_superheater)
        self.w12.set_attr(p=self.p_hpt_in)

        # high pressure turbine, the combustor inlet merge sets its outlet pressure
        self.hpt.set_attr(eta_s=self.eta_hpt)

        self.set_flow_specifications()

    def set_flow_specifications(self):
        """First step of the design: flows of oxygen, recycle and steam
        per fuel flow close to Fig. 8 in place of oxygen excess, combustor
        temperature and evaporator pinch."""
        scale = self.m_fuel / GrazCycle.m_fuel
        # Fig. 8 has 22.2 kg/s feed water. With this flow the temperatures in
        # the evaporator of the model would cross by 0.7 K.
        self.o2.set_attr(m=11.55 * scale)
        self.r1.set_attr(m=45.29 * scale)
        self.w5.set_attr(m=22.4 * scale)

    def set_design_specifications(self):
        """Second step: the specifications of Table 1."""
        self.o2.set_attr(m=None)
        self.r1.set_attr(m=None)
        self.w5.set_attr(m=None)
        self.combustor.set_attr(lamb=self.oxygen_excess)
        self.g1.set_attr(T=self.T_combustor)
        self.evaporator.set_attr(ttd_l=self.dT_evaporator)

    def solve_separators(self, solve, max_passes=8, tolerance=1e-7):
        """Solve and repeat with the saturation water content of the gas
        phase behind the separators until it does not change any more.
        :code:`solve` is the function that solves the network once."""
        for _ in range(max_passes):
            solve()
            water_condenser = saturation_water_fraction(self.v1)
            water_co2_separator = saturation_water_fraction(self.v4)
            water_bleed = saturation_water_fraction(self.b3)
            change = max(
                abs(water_condenser - self.v1.fluid.val["water"]),
                abs(water_co2_separator - self.v4.fluid.val["water"]),
                abs(water_bleed - self.b3.fluid.val["water"]),
            )
            if change < tolerance:
                return
            self.v1.set_attr(fluid={"water": water_condenser})
            self.v4.set_attr(fluid={"water": water_co2_separator})
            self.b3.set_attr(fluid={"water": water_bleed})
        raise RuntimeError(f"The water content behind the separators did not converge in {max_passes} passes.")

    def solve(self, solve):
        """Design in two steps: with the flows of Fig. 8, then with the
        specifications of Table 1 from that solution. :code:`solve` is the
        function that solves the network once."""
        self.solve_separators(solve)
        self.set_design_specifications()
        self.solve_separators(solve)

    # -- results --------------------------------------------------------------

    def co2_flow(self):
        """CO2 that leaves the cycle: outlet of C4 and gas of the bleed in
        kg/s."""
        return self.v5.m.val_SI + self.b3.m.val_SI

    def power_balance(self):
        """Power balance of Table 2 in MW and net efficiency in %."""
        P_htt = -(self.htt_1.P.val_SI + self.htt_2.P.val_SI + self.htt_3.P.val_SI)
        P_turbines = -(
            self.htt_1.P.val_SI + self.htt_2.P.val_SI + self.htt_3.P.val_SI + self.hpt.P.val_SI
            + self.cooling_turbine.P.val_SI + self.lpt.P.val_SI
        )
        P_compressors = self.c1.P.val_SI + self.c2.P.val_SI + self.c3.P.val_SI + self.c4.P.val_SI
        P_pumps = self.condensate_pump.P.val_SI + self.feed_pump.P.val_SI
        P_shaft = P_turbines - P_compressors - P_pumps
        Q = self.fuel.m.val_SI * self.lhv
        P_el = (
            P_shaft * self.eta_mechanical * self.eta_generator * self.eta_transformer
            - self.auxiliary_share * Q
        )
        P_oxygen = self.o2.m.val_SI * self.w_oxygen
        P_co2 = self.co2_flow() * self.w_co2
        P_net = P_el - P_oxygen - P_co2
        return {
            "P_HTT": P_htt / 1e6,
            "P_turbines": P_turbines / 1e6,
            "P_compression": (P_compressors + P_pumps) / 1e6,
            "P_compressors": P_compressors / 1e6,
            "P_oxygen": P_oxygen / 1e6,
            "P_net": P_net / 1e6,
            "eta_net": P_net / Q * 100,
        }

    def results(self):
        """Results in the format of the reference, index (table, item,
        quantity)."""
        power = self.power_balance()
        rows = [
            # gas loop
            ("stream", "oxygen", "m", self.o2.m.val),
            ("stream", "combustor out", "m", self.g1.m.val),
            ("stream", "HTT1 out", "T", self.g2.T.val),
            ("stream", "HTT2 out", "T", self.g3.T.val),
            ("stream", "superheater gas out", "T", self.g5.T.val),
            ("stream", "C1 in", "T", self.r2.T.val),
            ("stream", "C1 in", "m", self.r2.m.val),
            ("stream", "C1 out", "T", self.r3.T.val),
            ("stream", "C2 out", "T", self.r5.T.val),
            # low pressure part
            ("stream", "LPT in", "m", self.l2.m.val),
            ("stream", "LPT out", "T", self.l3.T.val),
            ("stream", "C3 in", "m", self.v1.m.val),
            ("stream", "C3 out", "T", self.v2.T.val),
            ("stream", "CO2 separator water", "m", self.v3w.m.val),
            ("stream", "C4 out", "T", self.v5.T.val),
            ("stream", "CO2 out", "m", self.co2_flow()),
            ("stream", "bleed", "m", self.b1.m.val),
            ("stream", "bleed gas", "m", self.b3.m.val),
            # water and steam
            ("stream", "water out", "m", self.w2x.m.val),
            ("stream", "feed pump in", "T", self.w5.T.val),
            ("stream", "feed pump out", "T", self.w6.T.val),
            ("stream", "economizer 1 out", "T", self.w7.T.val),
            ("stream", "economizer 2 out", "T", self.w8.T.val),
            ("stream", "intercooler steam out", "T", self.w10.T.val),
            ("stream", "HPT in", "T", self.w12.T.val),
            ("stream", "HPT in", "m", self.w12.m.val),
            ("stream", "HPT out", "T", self.w13.T.val),
            ("stream", "combustor steam", "m", self.s1.m.val),
            ("stream", "HTT2 cooling", "T", self.k2t.T.val),
            # mass fractions
            ("composition", "combustor out", "w_CO2", self.g1.fluid.val["CO2"] * 100),
            ("composition", "combustor out", "w_water", self.g1.fluid.val["water"] * 100),
            ("composition", "HTT3 out", "w_CO2", self.g4.fluid.val["CO2"] * 100),
            ("composition", "HTT3 out", "w_water", self.g4.fluid.val["water"] * 100),
            # power balance
            ("power", "plant", "P_HTT", power["P_HTT"]),
            ("power", "plant", "P_turbines", power["P_turbines"]),
            ("power", "plant", "P_compression", power["P_compression"]),
            ("power", "plant", "eta_net", power["eta_net"]),
        ]
        table = pd.DataFrame(rows, columns=["table", "item", "quantity", "value"])
        return table.set_index(["table", "item", "quantity"])["value"]


def relative_change(old, new):
    """Relative change of a coefficient, zero if it had no value yet."""
    return abs(new / old - 1) if old else 0.0


class GrazCycle2022(GrazCycle):
    """Plant of Mitterrutzner et al. (2022) at full load: the flow sheet of
    2005 with the deviations stated in that paper."""

    # heat input at full load, Table 4
    m_fuel = 113.75e6 / GrazCycle.lhv
    # oxygen of 95 % purity (p. 3)
    oxygen = {"O2": 0.95, "Ar": 0.0333, "N2": 0.0166}
    # p. 14
    dT_superheater = 15.0
    # HPT inlet pressure and LPT inlet temperature at full load, Table 4. No
    # pressure loss between superheater and HPT.
    p_hpt_in = 185.1
    T_hrsg_out = 203.2
    # cooling steam ratio of 13.4 % (Table 4) instead of the 13.7 % of 2005
    cooling_1 = GrazCycle.cooling_1 * 13.4 / 13.7
    cooling_2 = GrazCycle.cooling_2 * 13.4 / 13.7
    # calibrated: reproduces the exhaust temperature of 568.7 degC of Table 4
    # with this cooling model
    eta_htt_1 = 0.903
    eta_htt_2 = 0.903
    eta_htt_3 = 0.903
    # oxygen generation and compression, CO2 compression in J/kg (p. 5)
    w_oxygen = (757 + 325) * 1e3
    w_co2 = 300e3
    # exponent of the heat transfer capability over the mass flow, Eq. (14)
    kA_exponent = 0.58

    def key_figures(self, item):
        """Key figures of Table 4 of the paper in the long format of the
        reference."""
        balance = self.power_balance()
        values = {
            "P_HTT": balance["P_HTT"],
            "P_turbines": balance["P_turbines"],
            # the compression power of Table 4 is that of the compressors: only
            # then the printed electrical power fits the printed turbine power
            "P_compression": balance["P_compressors"],
            "P_oxygen": balance["P_oxygen"],
            "P_net": balance["P_net"],
            "w_water_HTT_out": self.g4.fluid.val["water"] * 100,
            "w_CO2_HTT_out": self.g4.fluid.val["CO2"] * 100,
            "T_HTT_out": self.g4.T.val,
            "p_HTT_in": self.g1.p.val,
            "p_HTT_out": self.g4.p.val,
            "T_HPT_in": self.w12.T.val,
            "p_HPT_in": self.w12.p.val,
            "T_LPT_in": self.l2.T.val,
            "T_C1_in": self.r2.T.val,
            "dT_HRSG_min": min(
                self.superheater.ttd_u.val_SI, self.superheater.ttd_l.val_SI,
                self.evaporator.ttd_u.val_SI, self.evaporator.ttd_l.val_SI,
                self.economizer_2.ttd_u.val_SI, self.economizer_2.ttd_l.val_SI,
                self.economizer_1.ttd_u.val_SI, self.economizer_1.ttd_l.val_SI,
            ),
            "m_oxygen": self.o2.m.val_SI,
            "m_CO2_out": self.co2_flow(),
            "m_C1": self.r2.m.val_SI,
        }
        index = pd.MultiIndex.from_tuples(
            [("part_load", item, quantity) for quantity in values], names=["table", "item", "quantity"]
        )
        return pd.Series(list(values.values()), index=index, name="value")

    # -- part load, control strategy S3 ---------------------------------------

    def store_design(self):
        """Design values the part load laws refer to."""
        self.design = {
            # heat transfer capability and hot side mass flow of the heat exchangers
            "kA_superheater": self.superheater.UA.val_SI, "m_superheater": self.g4.m.val_SI,
            "kA_evaporator": self.evaporator.UA.val_SI, "m_evaporator": self.g5.m.val_SI,
            "kA_economizer_2": self.economizer_2.UA.val_SI, "m_economizer_2": self.g6.m.val_SI,
            "kA_economizer_1": self.economizer_1.UA.val_SI, "m_economizer_1": self.r1.m.val_SI,
            "kA_intercooler": self.intercooler.UA.val_SI, "m_intercooler": self.r3.m.val_SI,
            # efficiency and inlet mass flow of the steam turbines
            "eta_hpt": self.hpt.eta_s.val_SI, "m_hpt": self.w12.m.val_SI,
            "eta_cooling_turbine": self.cooling_turbine.eta_s.val_SI, "m_cooling_turbine": self.k2.m.val_SI,
            "eta_lpt": self.lpt.eta_s.val_SI, "m_lpt": self.l2.m.val_SI,
            # efficiency and inlet mass flow of the compressors
            "eta_c1": self.c1.eta_s.val_SI, "m_c1": self.r2.m.val_SI,
            "eta_c2": self.c2.eta_s.val_SI, "m_c2": self.r4.m.val_SI,
            "eta_c3": self.c3.eta_s.val_SI, "m_c3": self.v1.m.val_SI,
            "eta_c4": self.c4.eta_s.val_SI, "m_c4": self.v4.m.val_SI,
            # nozzle numbers of the HTT sections and Stodola numbers of HPT and LPT
            "nozzle_htt_1": nozzle_number(self.g1m),
            "nozzle_htt_2": nozzle_number(self.g2m),
            "nozzle_htt_3": nozzle_number(self.g3),
            "stodola_hpt": stodola_number(self.w12, self.w13),
            "stodola_lpt": stodola_number(self.l2, self.l3),
            # pressure losses and their mass flows
            "dp_hrsg": self.g4.p.val - self.g7.p.val, "m_hrsg": self.g7.m.val_SI,
            "dp_intercooler": self.r3.p.val - self.r4.p.val, "m_recycle": self.r1.m.val_SI,
            "pr_share_c1": (
                math.log(self.r3.p.val_SI / self.r2.p.val_SI)
                / math.log(self.r5.p.val_SI / self.r2.p.val_SI)
            ),
            # preheater: pressure loss of the bleed and subcooling of the water behind it
            "pr_preheater": self.preheater.pr1.val_SI, "td_bubble_preheater": self.w4.td_bubble.val_SI,
            "cooling_1": self.cooling_1, "cooling_2": self.cooling_2,
            "cooling_ratio": (self.cooling_1 + self.cooling_2) * 100,
        }

    def set_part_load_specifications(self):
        """Replace the design specifications by the part load laws of the
        paper: choked nozzles of the HTT sections, Stodola law of HPT and
        LPT, heat transfer capability of the heat exchangers. The laws
        with coefficients that depend on the mass flows (kA, efficiency,
        pressure loss) are set by :py:meth:`update_coefficients`."""
        design = self.design

        # pressures follow from the turbines
        self.g2t.set_attr(p=None)
        self.g3t.set_attr(p=None)
        self.g4.set_attr(p=None)
        self.g7.set_attr(p=None)
        self.r5.set_attr(p=None)
        self.r4.set_attr(p=None, T=None)
        self.w12.set_attr(p=None)

        # bleed and deaerator follow the pressure behind the steam generator, the preheated water keeps its distance
        # to the boiling point
        self.b2.set_attr(p=None)
        self.preheater.set_attr(pr1=design["pr_preheater"])
        self.w4.set_attr(T=None, td_bubble=design["td_bubble_preheater"])

        # choked nozzles of the HTT sections
        self.nozzle_htt_1 = UserDefinedEquation(
            "choked nozzle HTT1", nozzle_func, nozzle_dependents, conns=[self.g1m],
            params={"design": design["nozzle_htt_1"]}, infer_composition=False
        )
        self.nozzle_htt_2 = UserDefinedEquation(
            "choked nozzle HTT2", nozzle_func, nozzle_dependents, conns=[self.g2m],
            params={"design": design["nozzle_htt_2"]}, infer_composition=False
        )
        self.nozzle_htt_3 = UserDefinedEquation(
            "choked nozzle HTT3", nozzle_func, nozzle_dependents, conns=[self.g3],
            params={"design": design["nozzle_htt_3"]}, infer_composition=False
        )

        # Stodola law of HPT and LPT
        self.stodola_hpt = UserDefinedEquation(
            "Stodola HPT", stodola_func, stodola_dependents, conns=[self.w12, self.w13],
            params={"design": design["stodola_hpt"]}, infer_composition=False
        )
        self.stodola_lpt = UserDefinedEquation(
            "Stodola LPT", stodola_func, stodola_dependents, conns=[self.l2, self.l3],
            params={"design": design["stodola_lpt"]}, infer_composition=False
        )
        self.nw.add_ude(
            self.nozzle_htt_1, self.nozzle_htt_2, self.nozzle_htt_3, self.stodola_hpt, self.stodola_lpt
        )

        # heat exchangers with the heat transfer capability of the design
        self.superheater.set_attr(ttd_u=None)
        self.evaporator.set_attr(ttd_l=None)
        self.w8.set_attr(x=None)
        self.g7.set_attr(T=None)

        self.update_coefficients(initial=True)

    def update_coefficients(self, initial=False):
        """Set the coefficients of the part load laws from the mass flows
        of the last solution; returns the largest relative change."""
        design = self.design

        def flow_ratio(conn, design_flow):
            return 1.0 if initial else conn.m.val_SI / design_flow

        # heat transfer capability over the hot side mass flow
        exponent = self.kA_exponent
        kA_superheater = design["kA_superheater"] * flow_ratio(self.g4, design["m_superheater"]) ** exponent
        kA_evaporator = design["kA_evaporator"] * flow_ratio(self.g5, design["m_evaporator"]) ** exponent
        kA_economizer_2 = design["kA_economizer_2"] * flow_ratio(self.g6, design["m_economizer_2"]) ** exponent
        kA_economizer_1 = design["kA_economizer_1"] * flow_ratio(self.r1, design["m_economizer_1"]) ** exponent
        kA_intercooler = design["kA_intercooler"] * flow_ratio(self.r3, design["m_intercooler"]) ** exponent

        # efficiency of the steam turbines over their mass flow, Eq. (4)
        eta_hpt = design["eta_hpt"] * steam_turbine_efficiency(flow_ratio(self.w12, design["m_hpt"]))
        eta_cooling_turbine = design["eta_cooling_turbine"] * steam_turbine_efficiency(
            flow_ratio(self.k2, design["m_cooling_turbine"])
        )
        eta_lpt = design["eta_lpt"] * steam_turbine_efficiency(flow_ratio(self.l2, design["m_lpt"]))

        # efficiency of the compressors over their mass flow, Eq. (12)
        eta_c1 = design["eta_c1"] * float(compressor_efficiency(flow_ratio(self.r2, design["m_c1"])))
        eta_c2 = design["eta_c2"] * float(compressor_efficiency(flow_ratio(self.r4, design["m_c2"])))
        eta_c3 = design["eta_c3"] * float(compressor_efficiency(flow_ratio(self.v1, design["m_c3"])))
        eta_c4 = design["eta_c4"] * float(compressor_efficiency(flow_ratio(self.v4, design["m_c4"])))

        # pressure losses, Eq. (15)
        dp_hrsg = design["dp_hrsg"] * flow_ratio(self.g7, design["m_hrsg"]) ** 2
        dp_intercooler = design["dp_intercooler"] * flow_ratio(self.r1, design["m_recycle"]) ** 2

        # C1 keeps its share of the pressure ratio of C1 and C2
        p_in = self.r2.p.val if not initial else self.p_hrsg_out
        p_out = self.r5.p.val if not initial else self.p_combustor_in
        p_c1 = p_in * (p_out / p_in) ** design["pr_share_c1"]

        change = 0.0
        if not initial:
            change = max(
                relative_change(self.superheater.UA.val, kA_superheater),
                relative_change(self.evaporator.UA.val, kA_evaporator),
                relative_change(self.economizer_2.UA.val, kA_economizer_2),
                relative_change(self.economizer_1.UA.val, kA_economizer_1),
                relative_change(self.intercooler.UA.val, kA_intercooler),
                relative_change(self.hpt.eta_s.val, eta_hpt),
                relative_change(self.cooling_turbine.eta_s.val, eta_cooling_turbine),
                relative_change(self.lpt.eta_s.val, eta_lpt),
                relative_change(self.c1.eta_s.val, eta_c1),
                relative_change(self.c2.eta_s.val, eta_c2),
                relative_change(self.c3.eta_s.val, eta_c3),
                relative_change(self.c4.eta_s.val, eta_c4),
                relative_change(self.economizer_2.dp1.val, dp_hrsg),
                relative_change(self.intercooler.dp1.val, dp_intercooler),
                relative_change(self.r3.p.val, p_c1),
            )

        self.superheater.set_attr(UA=kA_superheater)
        self.evaporator.set_attr(UA=kA_evaporator)
        self.economizer_2.set_attr(UA=kA_economizer_2, dp1=dp_hrsg)
        self.economizer_1.set_attr(UA=kA_economizer_1)
        self.intercooler.set_attr(UA=kA_intercooler, dp1=dp_intercooler)
        self.hpt.set_attr(eta_s=eta_hpt)
        self.cooling_turbine.set_attr(eta_s=eta_cooling_turbine)
        self.lpt.set_attr(eta_s=eta_lpt)
        self.c1.set_attr(eta_s=eta_c1)
        self.c2.set_attr(eta_s=eta_c2)
        self.c3.set_attr(eta_s=eta_c3)
        self.c4.set_attr(eta_s=eta_c4)
        self.r3.set_attr(p=p_c1)
        return change

    def set_operating_point(self, heat_input, cooling_ratio):
        """Heat input in MW and cooling steam ratio in % of a load."""
        self.fuel.set_attr(m=heat_input * 1e6 / self.lhv)
        factor = cooling_ratio / self.design["cooling_ratio"]
        self.k1.set_attr(m=Ref(self.g1, self.design["cooling_1"] * factor, 0))
        self.k2.set_attr(m=Ref(self.g1, self.design["cooling_2"] * factor, 0))

    def solve_part_load(self, solve, max_passes=30, tolerance=1e-5):
        """Solve an operating point: repeat with updated coefficients and
        separator water contents until they do not change any more.
        :code:`solve` is the function that solves the network once."""
        for _ in range(max_passes):
            self.solve_separators(solve)
            if self.update_coefficients() < tolerance:
                return
        raise RuntimeError(f"The coefficients of the part load laws did not converge in {max_passes} passes.")

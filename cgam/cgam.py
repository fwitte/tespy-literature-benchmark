"""CGAM cogeneration plant: gas turbine with air preheater and heat recovery
steam generator, after Bejan, Tsatsaronis and Moran (1996), as implemented
in the CGAM exergy model of Witte et al. (2022) and in the TESPy test suite.

Topology, state numbers of the CGAM problem:

- Air: ambient air (1) into the compressor, compressed air (2) through the
  cold side of the air preheater into the combustion chamber (3).
- Fuel: methane (10) into the combustion chamber.
- Flue gas: combustion chamber outlet (4) through the gas turbine (5), the
  hot side of the air preheater (6), the evaporator (6p) and the economizer
  to the stack (7).
- Water: feed water (8) through the economizer into the drum (8p), drum to
  evaporator (11) and back (11p), saturated steam to the process (9).
- Power: the gas turbine drives the compressor and the generator (net
  power to the grid).

Specifications:

- ambient air: pressure, temperature and composition (mole fractions with
  1.9 % water), methane: pressure and temperature,
- compressor: pressure ratio 10, isentropic efficiency 0.86,
- air preheater: pressure ratios 0.97 (flue gas) and 0.95 (air), air
  outlet temperature 850 K,
- combustion chamber: pressure ratio 0.95, 2 % heat loss (efficiency 0.98),
  outlet temperature 1520 K,
- gas turbine: isentropic efficiency 0.86, stack pressure 1.013 bar,
- evaporator and economizer: flue gas pressure ratio 0.95 ** 0.5 each, no
  water side pressure loss in the economizer,
- water: feed water 20 bar, 25 degC, 14 kg/s, economizer outlet 15 K below
  saturation, vapour quality 0.5 at the evaporator outlet,
- net power 30 MW.

The air mass flow follows from the net power, the fuel flow from the
turbine inlet temperature.
"""
import pandas as pd
from CoolProp.CoolProp import PropsSI

from tespy.components import Compressor
from tespy.components import DiabaticCombustionChamber
from tespy.components import Drum
from tespy.components import HeatExchanger
from tespy.components import PowerBus
from tespy.components import PowerSink
from tespy.components import Sink
from tespy.components import Source
from tespy.components import Turbine
from tespy.connections import Connection
from tespy.connections import PowerConnection
from tespy.models import ModelTemplate
from tespy.networks import Network

# ambient air, mole fractions of the CGAM problem
AIR_MOLAR = {"O2": 0.2059, "N2": 0.7748, "CO2": 0.0003, "H2O": 0.019, "CH4": 0}
MOLAR_MASS = {fluid: PropsSI("M", fluid) for fluid in AIR_MOLAR}


def mass_fractions(molar):
    M = sum(molar[fluid] * MOLAR_MASS[fluid] for fluid in molar)
    return {fluid: molar[fluid] * MOLAR_MASS[fluid] / M for fluid in molar}


def mole_fractions(mass):
    n = {fluid: mass.get(fluid, 0) / MOLAR_MASS[fluid] for fluid in MOLAR_MASS}
    total = sum(n.values())
    return {fluid: value / total for fluid, value in n.items()}


AIR = mass_fractions(AIR_MOLAR)
WATER = {fluid: 0 if fluid != "H2O" else 1 for fluid in AIR_MOLAR}
FUEL = {fluid: 0 if fluid != "CH4" else 1 for fluid in AIR_MOLAR}


class CGAM(ModelTemplate):
    """CGAM plant at its design point."""

    def _parameter_lookup(self):
        return {}

    def _create_network(self):
        self.nw = Network(iterinfo=False)
        self.nw.units.set_defaults(temperature="degC", pressure="bar", pressure_difference="bar", power="MW")

        # components
        self.ambient = Source("ambient air")
        self.methane = Source("methane")
        self.feed_water = Source("feed water")
        self.stack = Sink("chimney")
        self.process_steam = Sink("live steam")
        self.compressor = Compressor("AC")
        self.air_preheater = HeatExchanger("APH")
        self.combustion_chamber = DiabaticCombustionChamber("CC")
        self.turbine = Turbine("EXP")
        self.evaporator = HeatExchanger("EV")
        self.economizer = HeatExchanger("PH")
        self.drum = Drum("drum")
        self.shaft = PowerBus("shaft", num_in=1, num_out=2)
        self.grid = PowerSink("grid")

        # air and fuel
        self.c1 = Connection(self.ambient, "out1", self.compressor, "in1", label="1")
        self.c2 = Connection(self.compressor, "out1", self.air_preheater, "in2", label="2")
        self.c3 = Connection(self.air_preheater, "out2", self.combustion_chamber, "in1", label="3")
        self.c10 = Connection(self.methane, "out1", self.combustion_chamber, "in2", label="10")
        self.nw.add_conns(self.c1, self.c2, self.c3, self.c10)

        # flue gas
        self.c4 = Connection(self.combustion_chamber, "out1", self.turbine, "in1", label="4")
        self.c5 = Connection(self.turbine, "out1", self.air_preheater, "in1", label="5")
        self.c6 = Connection(self.air_preheater, "out1", self.evaporator, "in1", label="6")
        self.c6p = Connection(self.evaporator, "out1", self.economizer, "in1", label="6p")
        self.c7 = Connection(self.economizer, "out1", self.stack, "in1", label="7")
        self.nw.add_conns(self.c4, self.c5, self.c6, self.c6p, self.c7)

        # water and steam
        self.c8 = Connection(self.feed_water, "out1", self.economizer, "in2", label="8")
        self.c8p = Connection(self.economizer, "out2", self.drum, "in1", label="8p")
        self.c11 = Connection(self.drum, "out1", self.evaporator, "in2", label="11")
        self.c11p = Connection(self.evaporator, "out2", self.drum, "in2", label="11p")
        self.c9 = Connection(self.drum, "out2", self.process_steam, "in1", label="9")
        self.nw.add_conns(self.c8, self.c8p, self.c11, self.c11p, self.c9)

        # power
        self.e1 = PowerConnection(self.turbine, "power", self.shaft, "power_in1", label="e1")
        self.e2 = PowerConnection(self.shaft, "power_out1", self.compressor, "power", label="e2")
        self.e3 = PowerConnection(self.shaft, "power_out2", self.grid, "power", label="e3")
        self.nw.add_conns(self.e1, self.e2, self.e3)

        self.set_specifications()

    def set_specifications(self):
        # machines
        self.compressor.set_attr(pr=10, eta_s=0.86)
        self.turbine.set_attr(eta_s=0.86)

        # combustion chamber: 2 % heat loss
        self.combustion_chamber.set_attr(eta=0.98, pr=0.95)

        # heat exchangers
        self.air_preheater.set_attr(pr1=0.97, pr2=0.95)
        self.evaporator.set_attr(pr1=0.95 ** 0.5)
        self.economizer.set_attr(pr1=0.95 ** 0.5, pr2=1)

        # air, fuel and flue gas
        self.c1.set_attr(fluid=AIR, p=1.013, T=25)
        self.c3.set_attr(T=850 - 273.15)
        self.c10.set_attr(fluid=FUEL, p=12, T=25)
        self.c4.set_attr(T=1520 - 273.15)
        self.c7.set_attr(p=1.013)

        # water and steam
        self.c8.set_attr(fluid=WATER, p=20, T=25, m=14)
        self.c8p.set_attr(td_bubble=15)
        self.c11p.set_attr(x=0.5)

        # net power
        self.e3.set_attr(E=30)

    # -- results --------------------------------------------------------------

    def state_table(self):
        """Mass flow in kg/s, temperature in K and mole fractions of the
        states of the CGAM problem on the air and gas side."""
        rows = {}
        for c in (self.c1, self.c2, self.c3, self.c4, self.c5, self.c6, self.c6p, self.c7, self.c10):
            row = {"m": c.m.val_SI, "T": c.T.val_SI}
            row.update({f"y_{fluid}": value for fluid, value in mole_fractions(c.fluid.val).items()})
            rows[c.label] = row
        return pd.DataFrame(rows).T

    def compressor_power(self):
        """Power of the compressor in MW."""
        return self.compressor.P.val_SI / 1e6

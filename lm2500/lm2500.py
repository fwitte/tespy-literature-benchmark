"""Two-shaft aero-derivative gas turbine LM2500+ after Haglind and Elmegaard
(2009), simple model (Fig. 3) and complex model (Fig. 4), design and part
load with turbine constants.

Topology, simple model (Fig. 3):

- Air: ambient air (1) into the compressor C (2) and the combustion
  chamber CC.
- Fuel: marine gas oil (f) into CC.
- Flue gas: CC outlet (3) into the compressor turbine CT (4), the power
  turbine PT (5) and the stack.
- Power: two shafts. CT drives C directly over the gas generator shaft,
  PT drives the generator over the free power turbine shaft. The mechanical
  losses of each shaft sit between turbine and driven machine
  (:code:`Generator` components "gas generator shaft losses" and "PT shaft
  losses").

Topology, complex model (Fig. 4): as the simple model, plus the inlet duct
I (1 - 2) in front of the compressor, the overboard bleed (b) and the
cooling air (k1, k2) taken after the compressor, the cooling air k1 mixed
in after CC (5 - 6, the turbine inlet temperature TIT), k2 after CT (7 - 8)
and the exhaust duct E behind PT (9 - 10).

Specifications (Section 3, Tables 1 and 2):

- ambient air: 15 degC, 1.01325 bar, dry (no humidity is given),
- fuel: marine gas oil with an LHV of 42.798 MJ/kg, modelled as
  n-dodecane with the LHV of the paper, liquid at 25 degC,
- compressor: inlet mass flow 88.4 kg/s, pressure ratio 23.54,
- combustion chamber: 3 % pressure loss, no heat loss,
- mechanical efficiency 99 % on both shafts, generator efficiency 97.5 %,
- simple model: isentropic efficiency 83.8 % (C) and 86.5 % (CT, PT),
  combustor outlet temperature (COT) 1236 degC,
- complex model: isentropic efficiency 85 % (C) and 88 % (CT, PT), COT
  1310 degC, inlet and exhaust pressure loss 1 % and 2.9 %, 1 % bleed, 8 %
  and 2 % cooling air (shares of the inlet mass flow).

Part load with turbine constants (Section 4.1): both turbines follow
Stodola's cone law (the turbine constant of Eq. 6), all isentropic
efficiencies and relative pressure losses stay at their design values,
the shares of bleed and cooling air are retained, the generator efficiency
follows Eq. 9 with a copper loss fraction of 0.43. The electrical power
sets the load, inlet mass flow, pressure ratio and COT are results.
"""
import numpy as np

from tespy.components import Compressor
from tespy.components import DiabaticCombustionChamber
from tespy.components import Generator
from tespy.components import Merge
from tespy.components import PowerSink
from tespy.components import Sink
from tespy.components import Source
from tespy.components import Splitter
from tespy.components import Turbine
from tespy.components import Valve
from tespy.connections import Connection
from tespy.connections import PowerConnection
from tespy.connections import Ref
from tespy.models import ModelTemplate
from tespy.networks import Network
from tespy.tools import COMBUSTION_FLUIDS
from tespy.tools.characteristics import CharLine

# ambient temperature in degC and pressure in bar, heating value in J/kg
T0 = 15
P0 = 1.01325
LHV = 42.798e6
AIR = {"N2": 0.7552, "O2": 0.2314, "Ar": 0.0129, "CO2": 0.0005}
FUEL = {"nDodecane": 1}
ETA_GENERATOR = 0.975
COPPER_LOSS_FRACTION = 0.43
UNITS = {"temperature": "degC", "pressure": "bar", "mass_flow": "kg / s", "power": "kW", "heat": "kW"}

# the marine gas oil of the paper, n-dodecane carries its heating value
COMBUSTION_FLUIDS.add_fluid("nDodecane", LHV=LHV)


def generator_efficiency_char():
    """Eq. 9 as the ratio of part-load to design efficiency over the load."""
    load = np.linspace(0.05, 1.2, 116)
    eta = load * ETA_GENERATOR / (
        load * ETA_GENERATOR + (1 - ETA_GENERATOR)
        * ((1 - COPPER_LOSS_FRACTION) + COPPER_LOSS_FRACTION * load ** 2)
    )
    return CharLine(x=load, y=eta / ETA_GENERATOR)


class GasTurbineBase(ModelTemplate):
    """Part load and results shared by both models.

    The machine classes are attributes, so that the models with component maps
    (:code:`lm2500_maps.py`) use the same networks."""

    compressor_class = Compressor
    compressor_turbine_class = Turbine
    power_turbine_class = Turbine

    def _parameter_lookup(self):
        return {}

    def store_design(self):
        """Keep the solved design for the part-load solves."""
        self.design = self.nw.save()
        self.power_design = self.e_grid.E.val

    def set_part_load_specifications(self):
        """Turbine constants and generator part-load efficiency instead of
        inlet mass flow, pressure ratio and combustor outlet temperature."""
        self.inlet_air.set_attr(m=None)
        self.combustor_outlet.set_attr(T=None)
        self.compressor.set_attr(pr=None)
        self.compressor_turbine.set_attr(offdesign=["cone"])
        self.power_turbine.set_attr(offdesign=["cone"])
        self.generator.set_attr(design=["eta"], offdesign=["eta_char"])

    def set_load(self, load):
        """Electrical power in % of the design."""
        self.e_grid.set_attr(E=self.power_design * load / 100)

    # -- results --------------------------------------------------------------

    def results(self):
        """Power in kW, temperatures in degC, thermal efficiency in % and
        inlet mass flow in kg/s."""
        return {
            "P_E": self.e_grid.E.val,
            "T_exh": self.exhaust_gas.T.val,
            "eta_th": 100 * self.e_grid.E.val_SI / self.combustion.ti.val_SI,
            "TIT": self.turbine_inlet.T.val,
            "m_in": self.inlet_air.m.val,
            "pr": self.compressor.pr.val,
        }


class SimpleGasTurbine(GasTurbineBase):
    """Simple model of Fig. 3: compressor, combustion chamber and turbines."""

    def _create_network(self):
        self.nw = Network(iterinfo=False)
        self.nw.units.set_defaults(**UNITS)

        # components
        self.ambient = Source("ambient air")
        self.fuel_supply = Source("fuel")
        self.stack = Sink("stack")
        self.compressor = self.compressor_class("C")
        self.combustion = DiabaticCombustionChamber("CC")
        self.compressor_turbine = self.compressor_turbine_class("CT")
        self.power_turbine = self.power_turbine_class("PT")
        self.gas_generator_losses = Generator("gas generator shaft losses")
        self.power_turbine_losses = Generator("PT shaft losses")
        self.generator = Generator("generator")
        self.grid = PowerSink("grid")

        # air and flue gas, stream numbers of Fig. 3
        self.c1 = Connection(self.ambient, "out1", self.compressor, "in1", label="1")
        self.c2 = Connection(self.compressor, "out1", self.combustion, "in1", label="2")
        self.c3 = Connection(self.combustion, "out1", self.compressor_turbine, "in1", label="3")
        self.c4 = Connection(self.compressor_turbine, "out1", self.power_turbine, "in1", label="4")
        self.c5 = Connection(self.power_turbine, "out1", self.stack, "in1", label="5")
        self.nw.add_conns(self.c1, self.c2, self.c3, self.c4, self.c5)
        self.inlet_air, self.exhaust_gas = self.c1, self.c5
        self.combustor_outlet = self.turbine_inlet = self.c3

        # fuel
        self.cf = Connection(self.fuel_supply, "out1", self.combustion, "in2", label="f")
        self.nw.add_conns(self.cf)

        # shafts
        self.e_ct = PowerConnection(
            self.compressor_turbine, "power", self.gas_generator_losses, "power_in", label="e_ct"
        )
        self.e_c = PowerConnection(self.gas_generator_losses, "power_out", self.compressor, "power", label="e_c")
        self.e_pt = PowerConnection(self.power_turbine, "power", self.power_turbine_losses, "power_in", label="e_pt")
        self.e_gen = PowerConnection(self.power_turbine_losses, "power_out", self.generator, "power_in", label="e_gen")
        self.e_grid = PowerConnection(self.generator, "power_out", self.grid, "power", label="e_grid")
        self.nw.add_conns(self.e_ct, self.e_c, self.e_pt, self.e_gen, self.e_grid)

        self.set_specifications()

    def set_specifications(self):
        # machines
        self.compressor.set_attr(pr=23.54, eta_s=0.838)
        self.compressor_turbine.set_attr(eta_s=0.865)
        self.power_turbine.set_attr(eta_s=0.865)
        self.gas_generator_losses.set_attr(eta=0.99)
        self.power_turbine_losses.set_attr(eta=0.99)
        self.generator.set_attr(eta=ETA_GENERATOR, eta_char=generator_efficiency_char())

        # combustion
        self.combustion.set_attr(pr=0.97, eta=1)

        # air, fuel and flue gas
        self.c1.set_attr(fluid=AIR, T=T0, p=P0, m=88.4)
        self.c3.set_attr(T=1236)
        self.c5.set_attr(p=P0)
        self.cf.set_attr(fluid=FUEL, T=25, p=Ref(self.c2, 1, 0))


class ComplexGasTurbine(GasTurbineBase):
    """Complex model of Fig. 4: inlet and exhaust, bleed and cooling air."""

    def _create_network(self):
        self.nw = Network(iterinfo=False)
        self.nw.units.set_defaults(**UNITS)

        # components
        self.ambient = Source("ambient air")
        self.fuel_supply = Source("fuel")
        self.overboard = Sink("overboard bleed")
        self.stack = Sink("stack")
        self.inlet = Valve("I")
        self.compressor = self.compressor_class("C")
        self.air_splitter = Splitter("bleed and cooling air", num_out=4)
        self.combustion = DiabaticCombustionChamber("CC")
        self.nozzle_cooling_valve = Valve("nozzle cooling air valve")
        self.nozzle_cooling_mixer = Merge("nozzle cooling", num_in=2)
        self.compressor_turbine = self.compressor_turbine_class("CT")
        self.rotor_cooling_valve = Valve("rotor cooling air valve")
        self.rotor_cooling_mixer = Merge("rotor cooling", num_in=2)
        self.power_turbine = self.power_turbine_class("PT")
        self.exhaust = Valve("E")
        self.gas_generator_losses = Generator("gas generator shaft losses")
        self.power_turbine_losses = Generator("PT shaft losses")
        self.generator = Generator("generator")
        self.grid = PowerSink("grid")

        # air and flue gas, stream numbers in flow direction of Fig. 4
        self.c1 = Connection(self.ambient, "out1", self.inlet, "in1", label="1")
        self.c2 = Connection(self.inlet, "out1", self.compressor, "in1", label="2")
        self.c3 = Connection(self.compressor, "out1", self.air_splitter, "in1", label="3")
        self.c4 = Connection(self.air_splitter, "out1", self.combustion, "in1", label="4")
        self.c5 = Connection(self.combustion, "out1", self.nozzle_cooling_mixer, "in1", label="5")
        self.c6 = Connection(self.nozzle_cooling_mixer, "out1", self.compressor_turbine, "in1", label="6")
        self.c7 = Connection(self.compressor_turbine, "out1", self.rotor_cooling_mixer, "in1", label="7")
        self.c8 = Connection(self.rotor_cooling_mixer, "out1", self.power_turbine, "in1", label="8")
        self.c9 = Connection(self.power_turbine, "out1", self.exhaust, "in1", label="9")
        self.c10 = Connection(self.exhaust, "out1", self.stack, "in1", label="10")
        self.nw.add_conns(self.c1, self.c2, self.c3, self.c4, self.c5, self.c6, self.c7, self.c8, self.c9, self.c10)
        self.inlet_air, self.exhaust_gas = self.c1, self.c10
        self.combustor_outlet, self.turbine_inlet = self.c5, self.c6

        # bleed and cooling air
        self.cb = Connection(self.air_splitter, "out2", self.overboard, "in1", label="b")
        self.ck1 = Connection(self.air_splitter, "out3", self.nozzle_cooling_valve, "in1", label="k1")
        self.ck1t = Connection(self.nozzle_cooling_valve, "out1", self.nozzle_cooling_mixer, "in2", label="k1t")
        self.ck2 = Connection(self.air_splitter, "out4", self.rotor_cooling_valve, "in1", label="k2")
        self.ck2t = Connection(self.rotor_cooling_valve, "out1", self.rotor_cooling_mixer, "in2", label="k2t")
        self.nw.add_conns(self.cb, self.ck1, self.ck1t, self.ck2, self.ck2t)

        # fuel
        self.cf = Connection(self.fuel_supply, "out1", self.combustion, "in2", label="f")
        self.nw.add_conns(self.cf)

        # shafts
        self.e_ct = PowerConnection(
            self.compressor_turbine, "power", self.gas_generator_losses, "power_in", label="e_ct"
        )
        self.e_c = PowerConnection(self.gas_generator_losses, "power_out", self.compressor, "power", label="e_c")
        self.e_pt = PowerConnection(self.power_turbine, "power", self.power_turbine_losses, "power_in", label="e_pt")
        self.e_gen = PowerConnection(self.power_turbine_losses, "power_out", self.generator, "power_in", label="e_gen")
        self.e_grid = PowerConnection(self.generator, "power_out", self.grid, "power", label="e_grid")
        self.nw.add_conns(self.e_ct, self.e_c, self.e_pt, self.e_gen, self.e_grid)

        self.set_specifications()

    def set_specifications(self):
        # machines
        self.compressor.set_attr(pr=23.54, eta_s=0.85)
        self.compressor_turbine.set_attr(eta_s=0.88)
        self.power_turbine.set_attr(eta_s=0.88)
        self.gas_generator_losses.set_attr(eta=0.99)
        self.power_turbine_losses.set_attr(eta=0.99)
        self.generator.set_attr(eta=ETA_GENERATOR, eta_char=generator_efficiency_char())

        # combustion, inlet and exhaust
        self.combustion.set_attr(pr=0.97, eta=1)
        self.inlet.set_attr(pr=0.99)
        self.exhaust.set_attr(pr=0.971)

        # air, fuel and flue gas
        self.c1.set_attr(fluid=AIR, T=T0, p=P0, m=88.4)
        self.c5.set_attr(T=1310)
        self.c10.set_attr(p=P0)
        self.cf.set_attr(fluid=FUEL, T=25, p=Ref(self.c3, 1, 0))

        # bleed and cooling air in shares of the inlet mass flow
        self.cb.set_attr(m=Ref(self.c1, 0.01, 0))
        self.ck1.set_attr(m=Ref(self.c1, 0.08, 0))
        self.ck2.set_attr(m=Ref(self.c1, 0.02, 0))

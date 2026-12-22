"""Gas turbine of Zoder et al. (2018), Fig. 1, and the open cycle gas turbine
of the validation in Fig. 6.

Topology, stream numbers of Fig. 1:

- Air: ambient air (1) into the compressor AC (2), split into the cooling
  air (7) and the combustion air (3). The combustion air splits into the
  stoichiometric air (4) into the stoichiometric combustion SC and the
  excess air (5), which is throttled to the combustion chamber outlet
  pressure (6). The cooling air is throttled as well (8).
- Fuel: natural gas (10) into SC.
- Flue gas: SC outlet (11), the lambda mixer adds the excess air (12, the
  combustion chamber outlet COT), the TIT mixer adds the cooling air (13,
  the turbine inlet temperature of ISO 2314), expander EXP outlet (14).
- Power: the expander drives the compressor and the generator over one
  shaft. Mechanical and volumetric losses sit between the machines and the
  shaft.

The combustion chamber of the paper is split into the stoichiometric
combustion and two mixers, so that the exergy destruction of reaction,
mixing and pressure loss can be told apart. The overall air ratio lambda
is the mass flow relation of the excess and the stoichiometric air.

Specifications (Table 1):

- ambient air: 5 degC, 1.013 bar, 75 % relative humidity,
- fuel: composition of Table 1 at 5 degC, at compressor outlet pressure,
- compressor: pressure ratio 19, isentropic efficiency 0.875,
- combustion: 5 % pressure loss, 2 % heat loss, lambda 1.9,
- turbine inlet temperature (ISO 2314) 1340 degC, expander isentropic
  efficiency 0.89, exhaust at ambient pressure (open cycle),
- mechanical and volumetric efficiency 0.995 each on compressor and
  expander,
- net power 400 MW.
"""
from CoolProp.CoolProp import PropsSI

from tespy.components import Compressor
from tespy.components import DiabaticCombustionChamber
from tespy.components import Generator
from tespy.components import Merge
from tespy.components import Motor
from tespy.components import PowerBus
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
from tespy.tools.global_vars import COMBUSTION_FLUIDS

# ambient temperature in degC and pressure in bar
T0 = 5
P0 = 1.013
PRESSURE_RATIO = 19
TURBINE_INLET_TEMPERATURE = 1340
RELATIVE_HUMIDITY = 0.75
# mole fractions of Table 1, the published LHV of 39.89 MJ/kg only matches
# the fuel composition on a molar basis
DRY_AIR_MOLAR = {"N2": 0.7809, "O2": 0.2095, "CO2": 0.0003, "Ar": 0.0093}
FUEL_MOLAR = {
    "CH4": 0.8338, "N2": 0.103, "ethane": 0.036, "CO2": 0.018,
    "propane": 0.006, "butane": 0.002, "nHexane": 0.0007, "nPentane": 0.0005,
}
# mechanical times volumetric efficiency of compressor and expander
ETA_LOSSES = 0.995 * 0.995

# gas phase enthalpy of formation in kJ/mol, missing in TESPy's fuel list
for _fluid, _hf in {"nHexane": -167.1, "nPentane": -146.8}.items():
    if _fluid not in COMBUSTION_FLUIDS.fluids:
        COMBUSTION_FLUIDS.add_fluid(_fluid, hf=_hf)


def mass_fractions(molar):
    """Mass fractions of a composition in mole fractions."""
    mass = {fluid: x * PropsSI("M", fluid) for fluid, x in molar.items()}
    total = sum(mass.values())
    return {fluid: value / total for fluid, value in mass.items()}


def humid_air():
    """Mass fractions of the ambient air of Table 1."""
    x_water = RELATIVE_HUMIDITY * PropsSI("P", "T", T0 + 273.15, "Q", 1, "water") / (P0 * 1e5)
    molar = {fluid: x * (1 - x_water) for fluid, x in DRY_AIR_MOLAR.items()}
    molar["H2O"] = x_water
    return mass_fractions(molar)


AIR = humid_air()
FUEL = mass_fractions(FUEL_MOLAR)
UNITS = {
    "temperature": "degC", "temperature_difference": "delta_degC", "pressure": "bar",
    "enthalpy": "kJ / kg", "mass_flow": "kg / s", "heat": "MW", "power": "MW",
}


class GasTurbineBlock:
    """Gas turbine of Fig. 1 between a fuel port and an exhaust port, shared
    by the open cycle and the combined cycle.

    Parameters
    ----------
    nw : tespy.networks.Network
        Network to add the gas turbine to.
    fuel_inlet : tuple
        Component and outlet delivering the fuel to SC (stream 10).
    exhaust_outlet : tuple
        Component and inlet receiving the exhaust gas (stream 14).

    The shaft outlet :code:`power_out2` is the net power of the gas turbine.
    """

    def __init__(self, nw, fuel_inlet, exhaust_outlet):
        # components
        self.ambient = Source("ambient air")
        self.compressor = Compressor("AC")
        self.cooling_air_splitter = Splitter("cooling air splitter")
        self.combustion_air_splitter = Splitter("combustion air splitter")
        self.combustion = DiabaticCombustionChamber("SC")
        self.excess_air_valve = Valve("excess air valve")
        self.cooling_air_valve = Valve("cooling air valve")
        self.lambda_mixer = Merge("lambda mixer")
        self.tit_mixer = Merge("TIT mixer")
        self.expander = Turbine("EXP")
        self.expander_losses = Generator("EXP losses")
        self.compressor_losses = Motor("AC losses")
        self.shaft = PowerBus("GT shaft", num_in=1, num_out=2)

        # air, stream numbers of Fig. 1
        self.c1 = Connection(self.ambient, "out1", self.compressor, "in1", label="1")
        self.c2 = Connection(self.compressor, "out1", self.cooling_air_splitter, "in1", label="2")
        self.c3 = Connection(self.cooling_air_splitter, "out1", self.combustion_air_splitter, "in1", label="3")
        self.c4 = Connection(self.combustion_air_splitter, "out1", self.combustion, "in1", label="4")
        self.c5 = Connection(self.combustion_air_splitter, "out2", self.excess_air_valve, "in1", label="5")
        self.c6 = Connection(self.excess_air_valve, "out1", self.lambda_mixer, "in2", label="6")
        self.c7 = Connection(self.cooling_air_splitter, "out2", self.cooling_air_valve, "in1", label="7")
        self.c8 = Connection(self.cooling_air_valve, "out1", self.tit_mixer, "in2", label="8")
        nw.add_conns(self.c1, self.c2, self.c3, self.c4, self.c5, self.c6, self.c7, self.c8)

        # fuel and flue gas
        self.c10 = Connection(*fuel_inlet, self.combustion, "in2", label="10")
        self.c11 = Connection(self.combustion, "out1", self.lambda_mixer, "in1", label="11")
        self.c12 = Connection(self.lambda_mixer, "out1", self.tit_mixer, "in1", label="12")
        self.c13 = Connection(self.tit_mixer, "out1", self.expander, "in1", label="13")
        self.c14 = Connection(self.expander, "out1", *exhaust_outlet, label="14")
        nw.add_conns(self.c10, self.c11, self.c12, self.c13, self.c14)

        # shaft
        self.e_exp = PowerConnection(self.expander, "power", self.expander_losses, "power_in", label="e_exp")
        self.e_exp_shaft = PowerConnection(
            self.expander_losses, "power_out", self.shaft, "power_in1", label="e_exp_shaft"
        )
        self.e_ac_shaft = PowerConnection(
            self.shaft, "power_out1", self.compressor_losses, "power_in", label="e_ac_shaft"
        )
        self.e_ac = PowerConnection(self.compressor_losses, "power_out", self.compressor, "power", label="e_ac")
        nw.add_conns(self.e_exp, self.e_exp_shaft, self.e_ac_shaft, self.e_ac)

    def set_specifications(self, pressure_ratio=PRESSURE_RATIO, turbine_inlet_temperature=TURBINE_INLET_TEMPERATURE):
        # machines
        self.compressor.set_attr(pr=pressure_ratio, eta_s=0.875)
        self.expander.set_attr(eta_s=0.89)
        self.expander_losses.set_attr(eta=ETA_LOSSES)
        self.compressor_losses.set_attr(eta=ETA_LOSSES)

        # combustion: stoichiometric reaction, the air ratio 1.9 is the
        # excess air flow of 0.9 times the stoichiometric air flow
        self.combustion.set_attr(lamb=1, eta=0.98, pr=0.95)
        self.c5.set_attr(m=Ref(self.c4, 0.9, 0))

        # air, fuel and flue gas
        self.c1.set_attr(fluid=AIR, T=T0, p=P0)
        self.c10.set_attr(p=Ref(self.c2, 1, 0))
        self.c13.set_attr(T=turbine_inlet_temperature)

    # -- results --------------------------------------------------------------

    def fuel_input(self):
        """Fuel heat input (LHV) in MW."""
        return self.combustion.ti.val

    def lhv(self):
        """Lower heating value of the fuel in MJ/kg."""
        return self.combustion.ti.val_SI / self.c10.m.val_SI / 1e6


class GasTurbine(ModelTemplate):
    """Open cycle gas turbine without fuel preheater, as in the validation
    of Fig. 6."""

    def _parameter_lookup(self):
        return {}

    def _create_network(self):
        self.nw = Network(iterinfo=False)
        self.nw.units.set_defaults(**UNITS)

        # components
        self.fuel_supply = Source("fuel")
        self.stack = Sink("stack")
        self.grid = PowerSink("grid")
        self.gas_turbine = GasTurbineBlock(self.nw, (self.fuel_supply, "out1"), (self.stack, "in1"))

        # power
        self.e_net = PowerConnection(self.gas_turbine.shaft, "power_out2", self.grid, "power", label="e_net")
        self.nw.add_conns(self.e_net)

        self.set_specifications()

    def set_specifications(self, pressure_ratio=PRESSURE_RATIO, turbine_inlet_temperature=TURBINE_INLET_TEMPERATURE):
        self.gas_turbine.set_specifications(pressure_ratio, turbine_inlet_temperature)
        self.gas_turbine.c10.set_attr(fluid=FUEL, T=T0)
        self.gas_turbine.c14.set_attr(p=P0)
        self.e_net.set_attr(E=400)

    def set_operating_point(self, pressure_ratio, turbine_inlet_temperature):
        self.gas_turbine.compressor.set_attr(pr=pressure_ratio)
        self.gas_turbine.c13.set_attr(T=turbine_inlet_temperature)

    # -- results --------------------------------------------------------------

    def performance(self):
        """Net efficiency in %, specific work in kJ per kg of inlet air,
        exhaust temperature in degC and lower heating value in MJ/kg."""
        gt = self.gas_turbine
        return {
            "eta": 100 * self.e_net.E.val / gt.fuel_input(),
            "w": self.e_net.E.val_SI / gt.c1.m.val_SI / 1e3,
            "T_exhaust": gt.c14.T.val,
            "LHV": gt.lhv(),
        }

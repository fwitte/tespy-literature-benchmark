"""Combined cycle power plant after Liu and Karimi (2018): gas turbine with
cooled three-stage turbine and a triple-pressure reheat heat recovery steam
generator (HRSG).

Topology of Fig. 1 of the paper:

- Gas turbine: the air compressor has four sections, cooling air leaves
  behind stages 9, 13, 16 and 18 (Table 2): for the third nozzle row behind
  stage 9, for the second nozzle row behind stage 13, for both rotor rows
  behind stage 16 and for the first nozzle row behind stage 18. The cooling
  air of a nozzle row is mixed in front of its turbine stage, that of a
  rotor row behind it. A valve throttles the cooling air to the pressure at
  its mixing point.
- HRSG in the order of the flue gas: second high pressure (HP) superheater,
  reheater, first HP superheater, HP evaporator, intermediate pressure (IP)
  superheater, low pressure (LP) superheater, second HP economizer, IP
  evaporator, IP economizer, first HP economizer, LP evaporator, LP
  economizer. Every pressure level has a drum.
- Water and steam: the condensate is heated in the LP economizer and enters
  the LP drum, which also feeds the IP and the HP pump. HP steam expands to
  the reheat pressure, is mixed with the IP steam and reheated. The exhaust
  of the IP section is mixed with the LP steam.

Not modelled: desuperheaters, the recirculation of the LP economizer, the
cooling water pump.

Specifications:

- air: humid air with mass flow, temperature and pressure behind the inlet
  pressure loss,
- compressor: isentropic efficiency of every section from one polytropic
  efficiency, pressure behind every section from equal stage pressure
  ratios,
- cooling air: mass flow of every row as share of the air flow,
- combustor: fuel composition, mass flow, temperature and pressure,
  pressure ratio and efficiency,
- turbine: isentropic efficiency of every stage, pressure behind every
  stage from equal pressure ratios,
- HRSG: pressure loss of the gas side at its inlet, pressure ratio of the
  water side of every economizer and of the steam side of every superheater
  and the reheater, pinch of every evaporator, vapour content at every
  evaporator outlet, drum pressures, approach temperature at every drum
  inlet, steam temperatures,
- steam turbine and pumps: isentropic efficiencies,
- condenser: pressure, no pressure losses, cooling water inlet state and
  outlet temperature.
"""
import math

from CoolProp.CoolProp import HAPropsSI
from CoolProp.CoolProp import PropsSI

from tespy.components import Compressor
from tespy.components import Condenser
from tespy.components import CycleCloser
from tespy.components import DiabaticCombustionChamber
from tespy.components import Drum
from tespy.components import HeatExchanger
from tespy.components import Merge
from tespy.components import Pump
from tespy.components import Sink
from tespy.components import Source
from tespy.components import Splitter
from tespy.components import Turbine
from tespy.components import Valve
from tespy.connections import Connection
from tespy.models import ModelTemplate
from tespy.networks import Network

DRY_AIR = {"N2": 0.7551, "O2": 0.2314, "Ar": 0.0129, "CO2": 0.0006}
WATER = {"water": 1}


def humid_air(T, p, relative_humidity):
    """Mass fractions of humid air at temperature in K and pressure in Pa."""
    w = HAPropsSI("W", "T", T, "P", p, "R", relative_humidity)
    air = {name: x / (1 + w) for name, x in DRY_AIR.items()}
    air["water"] = w / (1 + w)
    return air


class CombinedCycle(ModelTemplate):
    """Combined cycle with the inputs of Tables 1 and 2 of Liu and Karimi
    (2018)."""

    # ambient and air compressor
    p_ambient = 1.013
    T_ambient = 15.0
    relative_humidity = 0.6
    inlet_pressure_loss = 0.005
    m_air = 635.0
    stages = 18
    pressure_ratio = 15.4
    eta_compressor = 0.88
    # combustor: fuel is methane with nitrogen, see lhv
    m_fuel = 14.74
    T_fuel = 15.0
    # lower heating value in J/kg from the printed gas turbine power,
    # efficiency and fuel flow: 257.2 MW / 0.3678 / 14.74 kg/s
    lhv = 257.2e6 / 0.3678 / 14.74
    eta_combustor = 0.995
    combustor_pressure_loss = 0.035
    # turbine
    eta_stage = 0.872
    exit_pressure_loss = 0.005
    # last stage of the four compressor sections, cooling air leaves behind
    # each of them (Table 2)
    bleed_stages = (9, 13, 16, 18)
    # cooling air per air flow (Table 2)
    cooling_air = {"nozzle 1": 0.079, "rotor 1": 0.033, "nozzle 2": 0.030, "rotor 2": 0.022, "nozzle 3": 0.018}
    # HRSG
    T_hp_superheater_1 = 510.0
    T_ip_superheater = 297.0
    T_lp_superheater = 295.0
    pinch = {"HP": 10.0, "IP": 10.0, "LP": 10.0}
    approach = {"HP": 18.0, "IP": 20.0, "LP": 34.7}
    gas_pressure_loss = 0.01
    water_pressure_loss = 0.05
    steam_pressure_loss = 0.03
    # steam turbine
    p_steam = {"HP": 98.8, "IP": 24.0, "LP": 4.0}
    T_hp = 565.0
    T_reheat = 565.0
    eta_steam = {"HP": 0.87, "IP": 0.91, "LP": 0.89}
    p_condenser = 0.074
    T_cooling_water = 25.0
    dT_cooling_water = 8.0
    eta_pump = 0.8
    # generator
    eta_mechanical = 0.99
    eta_generator = 0.985

    def __init__(self, **inputs):
        for name, value in inputs.items():
            if not hasattr(type(self), name):
                raise KeyError(f"{name} is not an input of {type(self).__name__}.")
            setattr(self, name, value)
        super().__init__()

    def _parameter_lookup(self):
        return {}

    def _create_network(self):
        self.nw = Network(iterinfo=False)
        self.nw.units.set_defaults(
            temperature="degC", pressure="bar", pressure_difference="bar", enthalpy="kJ/kg",
            power="MW", heat="MW",
        )

        # components of the gas turbine
        self.air_inlet = Source("air")
        self.fuel_inlet = Source("fuel")
        self.compressor_1 = Compressor("compressor to stage 9")
        self.compressor_2 = Compressor("compressor to stage 13")
        self.compressor_3 = Compressor("compressor to stage 16")
        self.compressor_4 = Compressor("compressor to stage 18")
        self.bleed_1 = Splitter("bleed stage 9")
        self.bleed_2 = Splitter("bleed stage 13")
        self.bleed_3 = Splitter("bleed stage 16", num_out=3)
        self.bleed_4 = Splitter("bleed stage 18")
        self.combustor = DiabaticCombustionChamber("combustor")
        self.turbine_1 = Turbine("turbine stage 1")
        self.turbine_2 = Turbine("turbine stage 2")
        self.turbine_3 = Turbine("turbine stage 3")
        self.valve_nozzle_1 = Valve("cooling air valve nozzle 1")
        self.valve_rotor_1 = Valve("cooling air valve rotor 1")
        self.valve_nozzle_2 = Valve("cooling air valve nozzle 2")
        self.valve_rotor_2 = Valve("cooling air valve rotor 2")
        self.valve_nozzle_3 = Valve("cooling air valve nozzle 3")
        self.merge_nozzle_1 = Merge("cooling merge nozzle 1")
        self.merge_rotor_1 = Merge("cooling merge rotor 1")
        self.merge_nozzle_2 = Merge("cooling merge nozzle 2")
        self.merge_rotor_2 = Merge("cooling merge rotor 2")
        self.merge_nozzle_3 = Merge("cooling merge nozzle 3")

        # components of the HRSG in the order of the flue gas
        self.hp_superheater_2 = HeatExchanger("HP superheater 2")
        self.reheater = HeatExchanger("reheater")
        self.hp_superheater_1 = HeatExchanger("HP superheater 1")
        self.hp_evaporator = HeatExchanger("HP evaporator")
        self.ip_superheater = HeatExchanger("IP superheater")
        self.lp_superheater = HeatExchanger("LP superheater")
        self.hp_economizer_2 = HeatExchanger("HP economizer 2")
        self.ip_evaporator = HeatExchanger("IP evaporator")
        self.ip_economizer = HeatExchanger("IP economizer")
        self.hp_economizer_1 = HeatExchanger("HP economizer 1")
        self.lp_evaporator = HeatExchanger("LP evaporator")
        self.lp_economizer = HeatExchanger("LP economizer")
        self.stack = Sink("stack")

        # components of the steam cycle
        self.hp_drum = Drum("HP drum")
        self.ip_drum = Drum("IP drum")
        self.lp_drum = Drum("LP drum")
        self.hp_turbine = Turbine("HP steam turbine")
        self.ip_turbine = Turbine("IP steam turbine")
        self.lp_turbine = Turbine("LP steam turbine")
        self.hp_pump = Pump("HP pump")
        self.ip_pump = Pump("IP pump")
        self.lp_pump = Pump("LP pump")
        self.condenser = Condenser("condenser")
        self.closer = CycleCloser("cycle closer")
        self.lp_drum_splitter = Splitter("LP drum splitter", num_out=3)
        self.reheat_merge = Merge("reheat merge")
        self.lp_merge = Merge("LP steam merge")
        self.cooling_water_inlet = Source("cooling water")
        self.cooling_water_outlet = Sink("cooling water out")

        # air through the compressor sections and the bleeds to the combustor
        self.a0 = Connection(self.air_inlet, "out1", self.compressor_1, "in1", label="compressor in")
        self.a1 = Connection(self.compressor_1, "out1", self.bleed_1, "in1", label="compressor stage 9")
        self.a2 = Connection(self.bleed_1, "out1", self.compressor_2, "in1", label="main air stage 9")
        self.a3 = Connection(self.compressor_2, "out1", self.bleed_2, "in1", label="compressor stage 13")
        self.a4 = Connection(self.bleed_2, "out1", self.compressor_3, "in1", label="main air stage 13")
        self.a5 = Connection(self.compressor_3, "out1", self.bleed_3, "in1", label="compressor stage 16")
        self.a6 = Connection(self.bleed_3, "out1", self.compressor_4, "in1", label="main air stage 16")
        self.a7 = Connection(self.compressor_4, "out1", self.bleed_4, "in1", label="compressor stage 18")
        self.a8 = Connection(self.bleed_4, "out1", self.combustor, "in1", label="main air stage 18")
        self.nw.add_conns(self.a0, self.a1, self.a2, self.a3, self.a4, self.a5, self.a6, self.a7, self.a8)

        # cooling air of the nozzle (n) and rotor (r) rows, each through a
        # valve, because the merges need equal pressures
        self.cn1 = Connection(self.bleed_4, "out2", self.valve_nozzle_1, "in1", label="cooling air nozzle 1")
        self.cn1t = Connection(
            self.valve_nozzle_1, "out1", self.merge_nozzle_1, "in2", label="cooling air nozzle 1 throttled"
        )
        self.cr1 = Connection(self.bleed_3, "out2", self.valve_rotor_1, "in1", label="cooling air rotor 1")
        self.cr1t = Connection(
            self.valve_rotor_1, "out1", self.merge_rotor_1, "in2", label="cooling air rotor 1 throttled"
        )
        self.cn2 = Connection(self.bleed_2, "out2", self.valve_nozzle_2, "in1", label="cooling air nozzle 2")
        self.cn2t = Connection(
            self.valve_nozzle_2, "out1", self.merge_nozzle_2, "in2", label="cooling air nozzle 2 throttled"
        )
        self.cr2 = Connection(self.bleed_3, "out3", self.valve_rotor_2, "in1", label="cooling air rotor 2")
        self.cr2t = Connection(
            self.valve_rotor_2, "out1", self.merge_rotor_2, "in2", label="cooling air rotor 2 throttled"
        )
        self.cn3 = Connection(self.bleed_1, "out2", self.valve_nozzle_3, "in1", label="cooling air nozzle 3")
        self.cn3t = Connection(
            self.valve_nozzle_3, "out1", self.merge_nozzle_3, "in2", label="cooling air nozzle 3 throttled"
        )
        self.nw.add_conns(
            self.cn1, self.cn1t, self.cr1, self.cr1t, self.cn2, self.cn2t, self.cr2, self.cr2t, self.cn3,
            self.cn3t,
        )

        # fuel and hot gas through the turbine stages with the cooling air
        # merges
        self.fuel = Connection(self.fuel_inlet, "out1", self.combustor, "in2", label="fuel")
        self.t0 = Connection(self.combustor, "out1", self.merge_nozzle_1, "in1", label="combustor out")
        self.t1 = Connection(self.merge_nozzle_1, "out1", self.turbine_1, "in1", label="stage 1 in")
        self.t2 = Connection(self.turbine_1, "out1", self.merge_rotor_1, "in1", label="stage 1 out")
        self.t3 = Connection(self.merge_rotor_1, "out1", self.merge_nozzle_2, "in1", label="stage 1 out cooled")
        self.t4 = Connection(self.merge_nozzle_2, "out1", self.turbine_2, "in1", label="stage 2 in")
        self.t5 = Connection(self.turbine_2, "out1", self.merge_rotor_2, "in1", label="stage 2 out")
        self.t6 = Connection(self.merge_rotor_2, "out1", self.merge_nozzle_3, "in1", label="stage 2 out cooled")
        self.t7 = Connection(self.merge_nozzle_3, "out1", self.turbine_3, "in1", label="stage 3 in")
        self.nw.add_conns(self.fuel, self.t0, self.t1, self.t2, self.t3, self.t4, self.t5, self.t6, self.t7)

        # flue gas through the HRSG
        self.g0 = Connection(self.turbine_3, "out1", self.hp_superheater_2, "in1", label="flue gas 0")
        self.g1 = Connection(self.hp_superheater_2, "out1", self.reheater, "in1", label="flue gas 1")
        self.g2 = Connection(self.reheater, "out1", self.hp_superheater_1, "in1", label="flue gas 2")
        self.g3 = Connection(self.hp_superheater_1, "out1", self.hp_evaporator, "in1", label="flue gas 3")
        self.g4 = Connection(self.hp_evaporator, "out1", self.ip_superheater, "in1", label="flue gas 4")
        self.g5 = Connection(self.ip_superheater, "out1", self.lp_superheater, "in1", label="flue gas 5")
        self.g6 = Connection(self.lp_superheater, "out1", self.hp_economizer_2, "in1", label="flue gas 6")
        self.g7 = Connection(self.hp_economizer_2, "out1", self.ip_evaporator, "in1", label="flue gas 7")
        self.g8 = Connection(self.ip_evaporator, "out1", self.ip_economizer, "in1", label="flue gas 8")
        self.g9 = Connection(self.ip_economizer, "out1", self.hp_economizer_1, "in1", label="flue gas 9")
        self.g10 = Connection(self.hp_economizer_1, "out1", self.lp_evaporator, "in1", label="flue gas 10")
        self.g11 = Connection(self.lp_evaporator, "out1", self.lp_economizer, "in1", label="flue gas 11")
        self.g12 = Connection(self.lp_economizer, "out1", self.stack, "in1", label="flue gas 12")
        self.nw.add_conns(
            self.g0, self.g1, self.g2, self.g3, self.g4, self.g5, self.g6, self.g7, self.g8, self.g9,
            self.g10, self.g11, self.g12,
        )

        # condensate and LP level
        self.w1 = Connection(self.condenser, "out1", self.closer, "in1", label="condensate")
        self.w2 = Connection(self.closer, "out1", self.lp_pump, "in1", label="LP pump in")
        self.w3 = Connection(self.lp_pump, "out1", self.lp_economizer, "in2", label="LP pump out")
        self.w4 = Connection(self.lp_economizer, "out2", self.lp_drum, "in1", label="LP economizer out")
        self.w5 = Connection(self.lp_drum, "out1", self.lp_drum_splitter, "in1", label="LP drum water")
        self.lp1 = Connection(self.lp_drum_splitter, "out1", self.lp_evaporator, "in2", label="LP evaporator in")
        self.lp2 = Connection(self.lp_evaporator, "out2", self.lp_drum, "in2", label="LP evaporator out")
        self.lp3 = Connection(self.lp_drum, "out2", self.lp_superheater, "in2", label="LP saturated steam")
        self.lp4 = Connection(self.lp_superheater, "out2", self.lp_merge, "in2", label="LP steam")
        self.nw.add_conns(
            self.w1, self.w2, self.w3, self.w4, self.w5, self.lp1, self.lp2, self.lp3, self.lp4
        )

        # IP level
        self.ip1 = Connection(self.lp_drum_splitter, "out2", self.ip_pump, "in1", label="IP pump in")
        self.ip2 = Connection(self.ip_pump, "out1", self.ip_economizer, "in2", label="IP pump out")
        self.ip3 = Connection(self.ip_economizer, "out2", self.ip_drum, "in1", label="IP economizer out")
        self.ip4 = Connection(self.ip_drum, "out1", self.ip_evaporator, "in2", label="IP evaporator in")
        self.ip5 = Connection(self.ip_evaporator, "out2", self.ip_drum, "in2", label="IP evaporator out")
        self.ip6 = Connection(self.ip_drum, "out2", self.ip_superheater, "in2", label="IP saturated steam")
        self.ip7 = Connection(self.ip_superheater, "out2", self.reheat_merge, "in2", label="IP steam")
        self.nw.add_conns(self.ip1, self.ip2, self.ip3, self.ip4, self.ip5, self.ip6, self.ip7)

        # HP level
        self.hp1 = Connection(self.lp_drum_splitter, "out3", self.hp_pump, "in1", label="HP pump in")
        self.hp2 = Connection(self.hp_pump, "out1", self.hp_economizer_1, "in2", label="HP pump out")
        self.hp3 = Connection(
            self.hp_economizer_1, "out2", self.hp_economizer_2, "in2", label="HP economizer 1 out"
        )
        self.hp4 = Connection(self.hp_economizer_2, "out2", self.hp_drum, "in1", label="HP economizer 2 out")
        self.hp5 = Connection(self.hp_drum, "out1", self.hp_evaporator, "in2", label="HP evaporator in")
        self.hp6 = Connection(self.hp_evaporator, "out2", self.hp_drum, "in2", label="HP evaporator out")
        self.hp7 = Connection(self.hp_drum, "out2", self.hp_superheater_1, "in2", label="HP saturated steam")
        self.hp8 = Connection(
            self.hp_superheater_1, "out2", self.hp_superheater_2, "in2", label="HP superheater 1 out"
        )
        self.hp9 = Connection(self.hp_superheater_2, "out2", self.hp_turbine, "in1", label="HP steam")
        self.nw.add_conns(
            self.hp1, self.hp2, self.hp3, self.hp4, self.hp5, self.hp6, self.hp7, self.hp8, self.hp9
        )

        # steam turbine with reheat
        self.s1 = Connection(self.hp_turbine, "out1", self.reheat_merge, "in1", label="cold reheat")
        self.s2 = Connection(self.reheat_merge, "out1", self.reheater, "in2", label="reheater in")
        self.s3 = Connection(self.reheater, "out2", self.ip_turbine, "in1", label="hot reheat")
        self.s4 = Connection(self.ip_turbine, "out1", self.lp_merge, "in1", label="IP exhaust")
        self.s5 = Connection(self.lp_merge, "out1", self.lp_turbine, "in1", label="LP turbine in")
        self.s6 = Connection(self.lp_turbine, "out1", self.condenser, "in1", label="exhaust steam")
        self.nw.add_conns(self.s1, self.s2, self.s3, self.s4, self.s5, self.s6)

        # cooling water
        self.cw1 = Connection(self.cooling_water_inlet, "out1", self.condenser, "in2", label="cooling water in")
        self.cw2 = Connection(self.condenser, "out2", self.cooling_water_outlet, "in1", label="cooling water out")
        self.nw.add_conns(self.cw1, self.cw2)

        self.set_specifications()

    def fuel_composition(self):
        """Methane diluted with nitrogen to the lower heating value."""
        lhv_methane = 50.01e6  # J/kg
        x = self.lhv / lhv_methane
        return {"CH4": x, "N2": 1 - x}

    def section_efficiency(self, stages):
        """Isentropic efficiency of a compressor section with the given
        number of stages from the polytropic efficiency of the whole
        compressor."""
        kappa = 1.39  # mean heat capacity ratio of air in the compressor
        exponent = (kappa - 1) / kappa
        eta_polytropic = exponent * math.log(self.pressure_ratio) / math.log(
            1 + (self.pressure_ratio ** exponent - 1) / self.eta_compressor
        )
        pr = self.pressure_ratio ** (stages / self.stages)
        return (pr ** exponent - 1) / (pr ** (exponent / eta_polytropic) - 1)

    def set_specifications(self):
        air = humid_air(self.T_ambient + 273.15, self.p_ambient * 1e5, self.relative_humidity)
        p_in = self.p_ambient * (1 - self.inlet_pressure_loss)
        p_out = p_in * self.pressure_ratio
        stage_1, stage_2, stage_3, stage_4 = self.bleed_stages

        # air compressor: equal pressure ratio of the stages
        self.compressor_1.set_attr(eta_s=self.section_efficiency(stage_1))
        self.compressor_2.set_attr(eta_s=self.section_efficiency(stage_2 - stage_1))
        self.compressor_3.set_attr(eta_s=self.section_efficiency(stage_3 - stage_2))
        self.compressor_4.set_attr(eta_s=self.section_efficiency(stage_4 - stage_3))
        self.a0.set_attr(fluid=air, m=self.m_air, T=self.T_ambient, p=p_in)
        self.a1.set_attr(p=p_in * self.pressure_ratio ** (stage_1 / self.stages))
        self.a3.set_attr(p=p_in * self.pressure_ratio ** (stage_2 / self.stages))
        self.a5.set_attr(p=p_in * self.pressure_ratio ** (stage_3 / self.stages))
        self.a7.set_attr(p=p_in * self.pressure_ratio ** (stage_4 / self.stages))

        # cooling air. The valves carry no specification, their outlet
        # pressure follows from the merges.
        self.cn1.set_attr(m=self.m_air * self.cooling_air["nozzle 1"])
        self.cr1.set_attr(m=self.m_air * self.cooling_air["rotor 1"])
        self.cn2.set_attr(m=self.m_air * self.cooling_air["nozzle 2"])
        self.cr2.set_attr(m=self.m_air * self.cooling_air["rotor 2"])
        self.cn3.set_attr(m=self.m_air * self.cooling_air["nozzle 3"])

        # combustor
        self.combustor.set_attr(pr=1 - self.combustor_pressure_loss, eta=self.eta_combustor)
        self.fuel.set_attr(fluid=self.fuel_composition(), m=self.m_fuel, T=self.T_fuel, p=p_out)

        # turbine: equal pressure ratio of the stages
        p_exhaust = self.p_ambient / (1 - self.gas_pressure_loss) / (1 - self.exit_pressure_loss)
        p_turbine_in = p_out * (1 - self.combustor_pressure_loss)
        ratio = (p_exhaust / p_turbine_in) ** (1 / 3)
        self.turbine_1.set_attr(eta_s=self.eta_stage)
        self.turbine_2.set_attr(eta_s=self.eta_stage)
        self.turbine_3.set_attr(eta_s=self.eta_stage)
        self.t2.set_attr(p=p_turbine_in * ratio)
        self.t5.set_attr(p=p_turbine_in * ratio ** 2)
        self.g0.set_attr(p=p_exhaust)

        # HRSG: the pressure loss of the gas side at its inlet, pressure loss
        # of the steam in superheaters and reheater and of the water in the
        # economizers, pinch of the evaporators. The water side of the
        # evaporators has the pressure of its drum.
        steam, water = 1 - self.steam_pressure_loss, 1 - self.water_pressure_loss
        self.hp_superheater_2.set_attr(pr1=self.p_ambient / p_exhaust, pr2=steam)
        self.reheater.set_attr(pr1=1, pr2=steam)
        self.hp_superheater_1.set_attr(pr1=1, pr2=steam)
        self.hp_evaporator.set_attr(pr1=1, ttd_l=self.pinch["HP"])
        self.ip_superheater.set_attr(pr1=1, pr2=steam)
        self.lp_superheater.set_attr(pr1=1, pr2=steam)
        self.hp_economizer_2.set_attr(pr1=1, pr2=water)
        self.ip_evaporator.set_attr(pr1=1, ttd_l=self.pinch["IP"])
        self.ip_economizer.set_attr(pr1=1, pr2=water)
        self.hp_economizer_1.set_attr(pr1=1, pr2=water)
        self.lp_evaporator.set_attr(pr1=1, ttd_l=self.pinch["LP"])
        self.lp_economizer.set_attr(pr1=1, pr2=water)

        # steam turbine, pumps and condenser
        self.hp_turbine.set_attr(eta_s=self.eta_steam["HP"])
        self.ip_turbine.set_attr(eta_s=self.eta_steam["IP"])
        self.lp_turbine.set_attr(eta_s=self.eta_steam["LP"])
        self.hp_pump.set_attr(eta_s=self.eta_pump)
        self.ip_pump.set_attr(eta_s=self.eta_pump)
        self.lp_pump.set_attr(eta_s=self.eta_pump)
        self.condenser.set_attr(pr1=1, pr2=1)

        # drum pressures from the steam pressures at the turbine and the
        # pressure losses of the superheaters behind the drum
        p_hp_drum = self.p_steam["HP"] / steam ** 2
        p_ip_drum = self.p_steam["IP"] / steam ** 2
        p_lp_drum = self.p_steam["LP"] / steam
        T_sat_hp = PropsSI("T", "P", p_hp_drum * 1e5, "Q", 0, "water") - 273.15
        T_sat_ip = PropsSI("T", "P", p_ip_drum * 1e5, "Q", 0, "water") - 273.15
        T_sat_lp = PropsSI("T", "P", p_lp_drum * 1e5, "Q", 0, "water") - 273.15

        # condensate and LP level
        self.w1.set_attr(p=self.p_condenser)
        self.w2.set_attr(fluid=WATER)
        self.w4.set_attr(T=T_sat_lp - self.approach["LP"])
        self.lp2.set_attr(x=0.3)
        self.lp3.set_attr(p=p_lp_drum)
        self.lp4.set_attr(T=self.T_lp_superheater)

        # IP level
        self.ip3.set_attr(T=T_sat_ip - self.approach["IP"])
        self.ip5.set_attr(x=0.3)
        self.ip6.set_attr(p=p_ip_drum)
        self.ip7.set_attr(T=self.T_ip_superheater)

        # HP level: the first economizer heats to the IP economizer outlet
        self.hp3.set_attr(T=T_sat_ip - self.approach["IP"])
        self.hp4.set_attr(T=T_sat_hp - self.approach["HP"])
        self.hp6.set_attr(x=0.3)
        self.hp7.set_attr(p=p_hp_drum)
        self.hp8.set_attr(T=self.T_hp_superheater_1)
        self.hp9.set_attr(T=self.T_hp)

        # reheat
        self.s3.set_attr(T=self.T_reheat)

        # cooling water
        self.cw1.set_attr(fluid=WATER, p=2, T=self.T_cooling_water)
        self.cw2.set_attr(T=self.T_cooling_water + self.dT_cooling_water)

    # -- results --------------------------------------------------------------

    def performance(self):
        """Powers in MW and temperatures in degC of Table 1. The steam turbine
        power is gross, the power of the pumps is not subtracted."""
        eta = self.eta_mechanical * self.eta_generator
        P_turbine = self.turbine_1.P.val_SI + self.turbine_2.P.val_SI + self.turbine_3.P.val_SI
        P_compressor = (
            self.compressor_1.P.val_SI + self.compressor_2.P.val_SI + self.compressor_3.P.val_SI
            + self.compressor_4.P.val_SI
        )
        P_gt = -(P_turbine + P_compressor) * eta
        P_st = -(self.hp_turbine.P.val_SI + self.ip_turbine.P.val_SI + self.lp_turbine.P.val_SI) * eta
        return {
            "P_GT": P_gt / 1e6, "P_ST": P_st / 1e6,
            "T_combustor_out": self.t0.T.val, "T_turbine_out": self.g0.T.val,
            "T_LP_turbine_in": self.s5.T.val, "T_stack": self.g12.T.val,
        }

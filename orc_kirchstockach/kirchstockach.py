"""Double-stage ORC of the geothermal power plant Kirchstockach after
Heberle, Jahrfeld and Brüggemann (2015).

Topology of Fig. 2 of the paper: two ORC modules with R245fa, a high
temperature (HT) and a low temperature (LT) module.

- HT module: pump (1 - 2), LHT preheater (2 - 3), HHT preheater (3 - 4),
  evaporator (4 - 5), turbine (5 - 5a), condenser (5a - 6).
- LT module: pump (7 - 8), preheater (8 - 9), evaporator (9 - 10), turbine
  (10 - 10a), condenser (10a - 11).
- Geothermal water: HT evaporator (A - B), HHT preheater (B - C) and LT
  evaporator (C - D) in series. Behind the LT evaporator it is split: one
  part heats the LT preheater (E - F), the other the LHT preheater
  (D2 - G), both are merged in front of the injection well (H).

Both evaporators deliver saturated vapour to the turbines, the condensers
are air cooled (modelled as heat sinks).

Specifications:

- isentropic efficiency of both pumps, outlet temperature of both turbines
  (5a, 10a), because the paper does not print the turbine efficiencies,
- pressure losses: the loss between pump and turbine of the HT module in
  equal parts on its three heat exchangers, the one of the LT module on its
  preheater, none on the geothermal water side and in the condensers,
- both modules: pressure and temperature at the pump inlet (1, 7), pressure
  at the pump outlet (2, 8), preheater outlet below saturation (4, 9),
  saturated vapour at the evaporator outlet (5, 10),
- geothermal water: temperature, pressure and mass flow at A, temperatures
  at C, D and G, mass flow through the LHT preheater (D2).
"""
import pandas as pd

from tespy.components import CycleCloser
from tespy.components import HeatExchanger
from tespy.components import Merge
from tespy.components import Pump
from tespy.components import SectionedHeatExchanger
from tespy.components import SimpleHeatExchanger
from tespy.components import Sink
from tespy.components import Source
from tespy.components import Splitter
from tespy.components import Turbine
from tespy.connections import Connection
from tespy.models import ModelTemplate
from tespy.networks import Network


class Kirchstockach(ModelTemplate):
    """Double-stage ORC with the set variables of Table 3 of the paper."""

    working_fluid = "R245fa"
    # geothermal water (state points A to H)
    T_A = 135.14
    m_geo = 122.37
    p_geo = 10.0
    T_C = 92.95
    T_D = 70.37
    m_lht = 67.89
    T_G = 51.66
    # HT module: pressures in bar at pump inlet, pump outlet, evaporator outlet
    p_1 = 1.49
    p_2 = 15.24
    p_5 = 13.85
    T_1 = 23.04
    # LT module
    p_7 = 1.55
    p_8 = 6.75
    p_10 = 5.97
    T_7 = 23.24
    # preheater outlet below saturation (design of the plant, p. 6)
    dT_preheater = 2.0
    # turbine outlet temperatures of Table 3 (RefProp)
    T_5a = 44.09
    T_10a = 37.46
    # pump efficiencies (text on p. 6)
    eta_ht_pump = 0.52
    eta_lt_pump = 0.50
    # pinch of the LHT preheater in the variation of its mass flow (Fig. 6)
    pinch_lht = 3.0

    def _parameter_lookup(self):
        return {}

    def _create_network(self):
        self.nw = Network(iterinfo=False)
        self.nw.units.set_defaults(
            temperature="degC", pressure="bar", pressure_difference="bar", enthalpy="kJ/kg",
            power="kW", heat="kW",
        )

        # components
        self.ht_pump = Pump("HT pump")
        self.lht_preheater = HeatExchanger("LHT preheater")
        self.hht_preheater = HeatExchanger("HHT preheater")
        self.ht_evaporator = SectionedHeatExchanger("HT evaporator")
        self.ht_turbine = Turbine("HT turbine")
        self.ht_condenser = SimpleHeatExchanger("HT condenser")
        self.ht_closer = CycleCloser("HT cycle closer")
        self.lt_pump = Pump("LT pump")
        self.lt_preheater = HeatExchanger("LT preheater")
        self.lt_evaporator = SectionedHeatExchanger("LT evaporator")
        self.lt_turbine = Turbine("LT turbine")
        self.lt_condenser = SimpleHeatExchanger("LT condenser")
        self.lt_closer = CycleCloser("LT cycle closer")
        self.geo_source = Source("production well")
        self.geo_split = Splitter("geothermal splitter")
        self.geo_merge = Merge("geothermal merge")
        self.geo_sink = Sink("injection well")

        # HT module, state points of Fig. 2
        self.c1 = Connection(self.ht_closer, "out1", self.ht_pump, "in1", label="1")
        self.c2 = Connection(self.ht_pump, "out1", self.lht_preheater, "in2", label="2")
        self.c3 = Connection(self.lht_preheater, "out2", self.hht_preheater, "in2", label="3")
        self.c4 = Connection(self.hht_preheater, "out2", self.ht_evaporator, "in2", label="4")
        self.c5 = Connection(self.ht_evaporator, "out2", self.ht_turbine, "in1", label="5")
        self.c5a = Connection(self.ht_turbine, "out1", self.ht_condenser, "in1", label="5a")
        self.c6 = Connection(self.ht_condenser, "out1", self.ht_closer, "in1", label="6")
        self.nw.add_conns(self.c1, self.c2, self.c3, self.c4, self.c5, self.c5a, self.c6)

        # LT module
        self.c7 = Connection(self.lt_closer, "out1", self.lt_pump, "in1", label="7")
        self.c8 = Connection(self.lt_pump, "out1", self.lt_preheater, "in2", label="8")
        self.c9 = Connection(self.lt_preheater, "out2", self.lt_evaporator, "in2", label="9")
        self.c10 = Connection(self.lt_evaporator, "out2", self.lt_turbine, "in1", label="10")
        self.c10a = Connection(self.lt_turbine, "out1", self.lt_condenser, "in1", label="10a")
        self.c11 = Connection(self.lt_condenser, "out1", self.lt_closer, "in1", label="11")
        self.nw.add_conns(self.c7, self.c8, self.c9, self.c10, self.c10a, self.c11)

        # geothermal water: E and F through the LT preheater, D2 and G through
        # the LHT preheater
        self.gA = Connection(self.geo_source, "out1", self.ht_evaporator, "in1", label="A")
        self.gB = Connection(self.ht_evaporator, "out1", self.hht_preheater, "in1", label="B")
        self.gC = Connection(self.hht_preheater, "out1", self.lt_evaporator, "in1", label="C")
        self.gD = Connection(self.lt_evaporator, "out1", self.geo_split, "in1", label="D")
        self.gE = Connection(self.geo_split, "out1", self.lt_preheater, "in1", label="E")
        self.gD2 = Connection(self.geo_split, "out2", self.lht_preheater, "in1", label="D2")
        self.gF = Connection(self.lt_preheater, "out1", self.geo_merge, "in1", label="F")
        self.gG = Connection(self.lht_preheater, "out1", self.geo_merge, "in2", label="G")
        self.gH = Connection(self.geo_merge, "out1", self.geo_sink, "in1", label="H")
        self.nw.add_conns(
            self.gA, self.gB, self.gC, self.gD, self.gE, self.gD2, self.gF, self.gG, self.gH,
        )

        self.set_specifications()

    def set_specifications(self):
        fluid = {self.working_fluid: 1}

        # machines: the efficiency of the turbines follows from their outlet
        # temperature (Table 3)
        self.ht_pump.set_attr(eta_s=self.eta_ht_pump)
        self.lt_pump.set_attr(eta_s=self.eta_lt_pump)
        self.c5a.set_attr(T=self.T_5a)
        self.c10a.set_attr(T=self.T_10a)

        # heat exchangers of the HT module: the pressure loss between pump
        # and turbine in equal parts on the three heat exchangers
        dp = (self.p_2 - self.p_5) / 3
        self.lht_preheater.set_attr(dp1=0, dp2=dp)
        self.hht_preheater.set_attr(dp1=0, dp2=dp)
        self.ht_evaporator.set_attr(dp1=0, dp2=dp)
        self.ht_condenser.set_attr(dp=0)

        # heat exchangers of the LT module: the pressure loss on the
        # preheater. Its geothermal water side is parallel to the one of the
        # LHT preheater and carries no pressure loss specification.
        self.lt_preheater.set_attr(dp2=self.p_8 - self.p_10)
        self.lt_evaporator.set_attr(dp1=0, dp2=0)
        self.lt_condenser.set_attr(dp=0)

        # working fluid of the HT module
        self.c1.set_attr(fluid=fluid, p=self.p_1, T=self.T_1)
        self.c2.set_attr(p=self.p_2)
        self.c4.set_attr(td_bubble=self.dT_preheater)
        self.c5.set_attr(x=1)

        # working fluid of the LT module
        self.c7.set_attr(fluid=fluid, p=self.p_7, T=self.T_7)
        self.c8.set_attr(p=self.p_8)
        self.c9.set_attr(td_bubble=self.dT_preheater)
        self.c10.set_attr(x=1)

        # geothermal water
        self.gA.set_attr(fluid={"water": 1}, T=self.T_A, p=self.p_geo, m=self.m_geo)
        self.gC.set_attr(T=self.T_C)
        self.gD.set_attr(T=self.T_D)
        self.gD2.set_attr(m=self.m_lht)
        self.gG.set_attr(T=self.T_G)

    def fix_design(self):
        """Fix what the variation of Fig. 6 keeps constant: turbine
        efficiencies and the pinch of the HT evaporator instead of the
        temperature at state point C."""
        # turbines
        self.ht_turbine.set_attr(eta_s=self.ht_turbine.eta_s.val)
        self.lt_turbine.set_attr(eta_s=self.lt_turbine.eta_s.val)
        self.c5a.set_attr(T=None)
        self.c10a.set_attr(T=None)

        # HT evaporator
        self.ht_evaporator.set_attr(td_pinch=self.ht_evaporator.td_pinch.val)
        self.gC.set_attr(T=None)

    def set_lht_flow(self, m, pinch_limited):
        """Mass flow of the LHT preheater: with the temperature at state
        point G of the design or, above the switch, with its pinch."""
        self.gD2.set_attr(m=m)
        if pinch_limited:
            self.gG.set_attr(T=None)
            self.lht_preheater.set_attr(ttd_u=self.pinch_lht)
        else:
            self.lht_preheater.set_attr(ttd_u=None)
            self.gG.set_attr(T=self.T_G)

    # -- results --------------------------------------------------------------

    def performance(self):
        """Power of both pumps in kW."""
        return {"P_pump_HT": self.ht_pump.P.val, "P_pump_LT": self.lt_pump.P.val}

    def state_table(self):
        """Temperatures and mass flows of the state points of Fig. 2."""
        conns = [
            self.c1, self.c2, self.c3, self.c4, self.c5, self.c5a,
            self.c7, self.c8, self.c9, self.c10, self.c10a,
            self.gA, self.gB, self.gC, self.gD, self.gE, self.gF, self.gG, self.gH,
        ]
        return pd.DataFrame({c.label: {"T": c.T.val, "m": c.m.val} for c in conns}).T

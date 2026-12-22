"""Kalina cycle system 11 and three double pressure Kalina cycles after
Bahrampoury and Behbahaninia (2017) as ModelTemplates.

Bahrampoury, Behbahaninia (2017), Thermodynamic optimization and
thermoeconomic analysis of four double pressure Kalina cycles driven from
Kalina cycle system 11, Energy Conversion and Management 152, 110-123,
flowsheets Fig. 1a (KCS 11) and Fig. 2 (KCS 111a, 112a, 112b). The
connections carry the stream numbers of the paper.

Topology of KCS 11 (Fig. 1a): pump (8 - 9), cold side of the regenerator
(9 - 10), evaporator heated by the flue gas (10 - 1, flue gas 12 - 14),
separator with the vapor (2) to the turbine (2 - 4) and the liquid (3)
through the hot side of the regenerator (3 - 5) and the pressure valve
(5 - 6), mixer of both streams (7), condenser (7 - 8).

The double pressure cycles (Fig. 2) absorb the heat of the flue gas at two
pressure levels: the high pressure evaporator (HP eva) first, then the low
pressure evaporator (LP eva). Each level has its own separator (sep1 at the
medium pressure, sep2 at the high pressure), both vapors drive one turbine
with two inlets. The high temperature regenerator (HT reg) cools the liquid
of sep2 and the low temperature regenerator (LT reg) preheats the basic
stream behind pump1.

- KCS 111a: the liquid of sep1 is pumped to the high pressure (pump2, 3 -
  7), the vapor of sep1 is superheated in the HT reg (2 - 4) before the
  turbine, the liquid of sep2 passes HT reg and LT reg (13 - 5 - 8).
- KCS 112a: the basic stream is split behind the LT reg (17), one part
  goes to the LP eva (18 - 1), the other is pumped to the high pressure
  (pump2, 19 - 11). The vapor of sep1 is superheated in the HT reg (2 - 4),
  the liquid of sep2 is throttled behind the HT reg (5 - 6) and mixed with
  the liquid of sep1 (mix1, 7) in front of the LT reg.
- KCS 112b: as 112a, but the HT reg heats the basic stream between LP eva
  and sep1 (4 - 1), the vapor of sep1 goes to the turbine directly.

Specifications (Section 2, Table 3):

- isentropic efficiency of the turbine 0.85 and of the pumps 0.7,
- no pressure losses, adiabatic separators,
- pinch temperature difference of 8 K in all evaporators and regenerators,
- condenser outlet saturated liquid at 308.15 K,
- basic stream: NH3 mass fraction 0.6 and mass flow 0.3 kg/s, medium
  pressure 1500 kPa (pump1 outlet), high pressure 2500 kPa (pump2 outlet),
- KCS 112: mass ratio of the split 0.5,
- flue gas: molar composition CO2 0.03, H2O 0.07, O2 0.15, N2 0.75, inlet
  413.15 K, 3 kg/s, 100 kPa.

Mapping to TESPy:

- working fluid: :code:`SolutionConnection` with the IAPWS G4-01 pair
  "nh3-water", the paper uses REFPROP 9.1 with "Ammonia (Lemmon)",
- separator: adiabatic :code:`Desorber` (:code:`Q=0`) with the vapor in
  equilibrium with the leaving liquid, i.e. an isothermal, isobaric flash,
- economizer and evaporator (KCS 11) and economizer and LP eva (double
  pressure cycles) are one heat exchanger: in all state tables of the paper
  the economizer has no duty (equal temperatures before and behind it on
  both sides), so its outlet states (11 and 13 of KCS 11, 17 and 21 of KCS
  111, 23 of KCS 112) are not modelled,
- pinch: the end temperature difference of 8 K is set at the end where the
  state tables of the paper put it. KCS 112: the cold outlet of the LT reg
  (17) is saturated liquid, the limit of the solution procedure (Fig. 3),
  because pump2 behind the split needs liquid; the LT reg has no 8 K
  difference in Table 6,
- turbine with two inlets (Eq. 3, 4): two :code:`Turbine` from the vapor
  of sep2 (12) and of sep1 to the condenser pressure with the same
  isentropic efficiency and a :code:`Merge` of both outlets (14). The paper
  takes the isentropic outlet state from the mass weighted entropy of both
  inlets, which gives about 0.4 % more turbine power in KCS 111a,
- the cycle closer sits between the last mixer and the condenser, the NH3
  mass fraction is set on the condenser outlet. The cycle closer does not
  equate the composition, which removes the redundant NH3 balance of the
  closed loop.
- optima of KCS 11 (Table 8): with other inputs the temperatures cross
  inside the regenerator and the evaporator when the pinch sits at the
  ends, so both are :code:`SectionedHeatExchanger` and
  :code:`KCS11.set_internal_pinch` replaces the end temperature
  differences by :code:`td_pinch`. The section boundaries include the
  bubble and dew points, five sections suffice. The double pressure cycles
  use plain heat exchangers.
"""
import warnings

import numpy as np
import pandas as pd

from tespy.components import CycleCloser
from tespy.components import Desorber
from tespy.components import HeatExchanger
from tespy.components import Merge
from tespy.components import Pump
from tespy.components import SectionedHeatExchanger
from tespy.components import SimpleHeatExchanger
from tespy.components import Sink
from tespy.components import Source
from tespy.components import Splitter
from tespy.components import Turbine
from tespy.components import Valve
from tespy.connections import Connection
from tespy.connections import SolutionConnection
from tespy.models import ModelTemplate
from tespy.networks import Network

warnings.filterwarnings("ignore", message="The absorption cycle modeling")

# flue gas of Table 3, molar composition converted to mass fractions
MOLAR_MASS = {"CO2": 44.0095, "water": 18.01528, "O2": 31.9988, "N2": 28.0134}
MOLE_FRACTION = {"CO2": 0.03, "water": 0.07, "O2": 0.15, "N2": 0.75}
MOLAR_MASS_FLUE = sum(MOLE_FRACTION[k] * MOLAR_MASS[k] for k in MOLE_FRACTION)
FLUE_GAS = {k: MOLE_FRACTION[k] * MOLAR_MASS[k] / MOLAR_MASS_FLUE for k in MOLE_FRACTION}
# the sectioned heat exchangers add the bubble and dew points of NH3-water
# as section boundaries, five sections give the result of 20
PINCH_SECTIONS = 5


class KalinaCycle(ModelTemplate):
    """Inputs, solution and results shared by the cycles of the paper."""

    # flue gas (Table 3)
    T_flue = 413.15
    m_flue = 3.0
    p_flue = 100.0
    # basic stream and pressure levels (Table 3)
    x_basic = 0.6
    m_basic = 0.3
    p_medium = 1500.0
    p_high = 2500.0
    split_ratio = 0.5
    # assumptions of Section 2
    T_condenser = 308.15
    eta_turbine = 0.85
    eta_pump = 0.7
    td_pinch = 8.0

    def __init__(self, **inputs):
        for name, value in inputs.items():
            if not hasattr(type(self), name):
                raise KeyError(f"{name} is not an input of {type(self).__name__}.")
            setattr(self, name, value)
        super().__init__()

    def _parameter_lookup(self):
        return {}

    def _network(self):
        nw = Network(iterinfo=False)
        nw.units.set_defaults(temperature="K", pressure="kPa", enthalpy="kJ/kg", power="W", heat="W")
        return nw

    # -- results --------------------------------------------------------------

    def state_table(self):
        """Temperature, NH3 mass fraction, pressure and mass flow of the
        streams of the paper."""
        rows = {}
        for c in self.paper_streams():
            xi = c.xi.val if isinstance(c, SolutionConnection) else np.nan
            rows[c.label] = {"T": c.T.val, "xi": xi, "p": c.p.val, "m": c.m.val}
        return pd.DataFrame(rows).T

    def _performance(self, turbines, pumps, evaporators):
        """Net power (Eq. 6) and heat input in W."""
        W_net = -sum(t.P.val for t in turbines) - sum(p.P.val for p in pumps)
        Q = -sum(e.Q.val for e in evaporators)
        return {"W_net": W_net, "Q": Q}


class KCS11(KalinaCycle):
    """Base cycle KCS 11 (Fig. 1a)."""

    def _create_network(self):
        self.nw = self._network()

        # components
        self.pump = Pump("pump")
        self.regenerator = SectionedHeatExchanger("reg", num_sections=PINCH_SECTIONS)
        self.evaporator = SectionedHeatExchanger("eva", num_sections=PINCH_SECTIONS)
        self.separator = Desorber("sep", vapor_state="outlet-equilibrium")
        self.turbine = Turbine("tur")
        self.valve = Valve("pv")
        self.mixer = Merge("mix")
        self.cycle_closer = CycleCloser("cycle closer")
        self.condenser = SimpleHeatExchanger("con")
        self.flue_source = Source("flue gas in")
        self.flue_sink = Sink("flue gas out")

        # working fluid, stream numbers of Fig. 1a; 7m is the mixer outlet in
        # front of the cycle closer
        self.c1 = SolutionConnection(self.evaporator, "out2", self.separator, "in1", label="1")
        self.c2 = SolutionConnection(self.separator, "out2", self.turbine, "in1", label="2")
        self.c3 = SolutionConnection(self.separator, "out1", self.regenerator, "in1", label="3")
        self.c4 = SolutionConnection(self.turbine, "out1", self.mixer, "in1", label="4")
        self.c5 = SolutionConnection(self.regenerator, "out1", self.valve, "in1", label="5")
        self.c6 = SolutionConnection(self.valve, "out1", self.mixer, "in2", label="6")
        self.c7m = SolutionConnection(self.mixer, "out1", self.cycle_closer, "in1", label="7m")
        self.c7 = SolutionConnection(self.cycle_closer, "out1", self.condenser, "in1", label="7")
        self.c8 = SolutionConnection(self.condenser, "out1", self.pump, "in1", label="8", mixing_rule="nh3-water")
        self.c9 = SolutionConnection(self.pump, "out1", self.regenerator, "in2", label="9")
        self.c10 = SolutionConnection(self.regenerator, "out2", self.evaporator, "in2", label="10")
        self.nw.add_conns(
            self.c1, self.c2, self.c3, self.c4, self.c5, self.c6, self.c7m, self.c7, self.c8, self.c9,
            self.c10,
        )

        # flue gas
        self.c12 = Connection(self.flue_source, "out1", self.evaporator, "in1", label="12")
        self.c14 = Connection(self.evaporator, "out1", self.flue_sink, "in1", label="14")
        self.nw.add_conns(self.c12, self.c14)

        self.set_specifications()

    def set_specifications(self):
        # machines
        self.pump.set_attr(eta_s=self.eta_pump)
        self.turbine.set_attr(eta_s=self.eta_turbine)

        # separator and heat exchangers without pressure losses, the pinch
        # at the ends of Table 4
        self.separator.set_attr(Q=0)
        self.regenerator.set_attr(pr1=1, pr2=1, ttd_l=self.td_pinch)
        self.evaporator.set_attr(pr1=1, pr2=1, ttd_l=self.td_pinch)
        self.condenser.set_attr(pr=1)

        # working fluid
        self.c8.set_attr(xi=self.x_basic, x=0, T=self.T_condenser, m=self.m_basic)
        self.c9.set_attr(p=self.p_medium)
        # starting value: with the pinch at the ends the model does not converge
        # without it
        self.c10.set_attr(T0=self.T_condenser + 30)

        # flue gas
        self.c12.set_attr(fluid=FLUE_GAS, T=self.T_flue, p=self.p_flue, m=self.m_flue)

    def paper_streams(self):
        return [
            self.c1, self.c2, self.c3, self.c4, self.c5, self.c6, self.c7, self.c8, self.c9, self.c10,
            self.c12, self.c14,
        ]

    def set_internal_pinch(self):
        """Pinch as the smallest temperature difference inside both heat
        exchangers (Eq. 10, 11) instead of at their ends."""
        self.regenerator.set_attr(ttd_l=None, td_pinch=self.td_pinch)
        self.evaporator.set_attr(ttd_l=None, td_pinch=self.td_pinch)

    def performance(self):
        return self._performance([self.turbine], [self.pump], [self.evaporator])


class KCS111a(KalinaCycle):
    """Double pressure cycle KCS 111a (Fig. 2a)."""

    def _create_network(self):
        self.nw = self._network()

        # components
        self.pump1 = Pump("pump1")
        self.pump2 = Pump("pump2")
        self.lt_regenerator = HeatExchanger("LT reg")
        self.ht_regenerator = HeatExchanger("HT reg")
        self.lp_evaporator = HeatExchanger("LP eva")
        self.hp_evaporator = HeatExchanger("HP eva")
        self.separator1 = Desorber("sep1", vapor_state="outlet-equilibrium")
        self.separator2 = Desorber("sep2", vapor_state="outlet-equilibrium")
        self.turbine_hp = Turbine("tur2 HP inlet")
        self.turbine_lp = Turbine("tur2 LP inlet")
        self.turbine_outlet = Merge("tur2 outlet")
        self.valve = Valve("pv")
        self.mixer = Merge("mix1")
        self.cycle_closer = CycleCloser("cycle closer")
        self.condenser = SimpleHeatExchanger("con")
        self.flue_source = Source("flue gas in")
        self.flue_sink = Sink("flue gas out")

        # working fluid, stream numbers of Fig. 2a; "14 HP" and "14 LP" are
        # the outlets of both turbine inlets, 10m the mixer outlet in front
        # of the cycle closer
        self.c15 = SolutionConnection(self.condenser, "out1", self.pump1, "in1", label="15", mixing_rule="nh3-water")
        self.c16 = SolutionConnection(self.pump1, "out1", self.lt_regenerator, "in2", label="16")
        self.c6 = SolutionConnection(self.lt_regenerator, "out2", self.lp_evaporator, "in2", label="6")
        self.c1 = SolutionConnection(self.lp_evaporator, "out2", self.separator1, "in1", label="1")
        self.c2 = SolutionConnection(self.separator1, "out2", self.ht_regenerator, "in2", label="2")
        self.c4 = SolutionConnection(self.ht_regenerator, "out2", self.turbine_lp, "in1", label="4")
        self.c3 = SolutionConnection(self.separator1, "out1", self.pump2, "in1", label="3")
        self.c7 = SolutionConnection(self.pump2, "out1", self.hp_evaporator, "in2", label="7")
        self.c11 = SolutionConnection(self.hp_evaporator, "out2", self.separator2, "in1", label="11")
        self.c12 = SolutionConnection(self.separator2, "out2", self.turbine_hp, "in1", label="12")
        self.c13 = SolutionConnection(self.separator2, "out1", self.ht_regenerator, "in1", label="13")
        self.c5 = SolutionConnection(self.ht_regenerator, "out1", self.lt_regenerator, "in1", label="5")
        self.c8 = SolutionConnection(self.lt_regenerator, "out1", self.valve, "in1", label="8")
        self.c9 = SolutionConnection(self.valve, "out1", self.mixer, "in2", label="9")
        self.c14hp = SolutionConnection(self.turbine_hp, "out1", self.turbine_outlet, "in1", label="14 HP")
        self.c14lp = SolutionConnection(self.turbine_lp, "out1", self.turbine_outlet, "in2", label="14 LP")
        self.c14 = SolutionConnection(self.turbine_outlet, "out1", self.mixer, "in1", label="14")
        self.c10m = SolutionConnection(self.mixer, "out1", self.cycle_closer, "in1", label="10m")
        self.c10 = SolutionConnection(self.cycle_closer, "out1", self.condenser, "in1", label="10")
        self.nw.add_conns(
            self.c15, self.c16, self.c6, self.c1, self.c2, self.c4, self.c3, self.c7, self.c11, self.c12,
            self.c13, self.c5, self.c8, self.c9, self.c14hp, self.c14lp, self.c14, self.c10m, self.c10,
        )

        # flue gas
        self.c18 = Connection(self.flue_source, "out1", self.hp_evaporator, "in1", label="18")
        self.c19 = Connection(self.hp_evaporator, "out1", self.lp_evaporator, "in1", label="19")
        self.c20 = Connection(self.lp_evaporator, "out1", self.flue_sink, "in1", label="20")
        self.nw.add_conns(self.c18, self.c19, self.c20)

        self.set_specifications()

    def set_specifications(self):
        # machines
        self.pump1.set_attr(eta_s=self.eta_pump)
        self.pump2.set_attr(eta_s=self.eta_pump)
        self.turbine_hp.set_attr(eta_s=self.eta_turbine)
        self.turbine_lp.set_attr(eta_s=self.eta_turbine)

        # separators and heat exchangers without pressure losses, the pinch
        # at the ends of Table 5
        self.separator1.set_attr(Q=0)
        self.separator2.set_attr(Q=0)
        self.lt_regenerator.set_attr(pr1=1, pr2=1, ttd_l=self.td_pinch)
        self.ht_regenerator.set_attr(pr1=1, pr2=1, ttd_u=self.td_pinch)
        self.lp_evaporator.set_attr(pr1=1, pr2=1, ttd_l=self.td_pinch)
        self.hp_evaporator.set_attr(pr1=1, pr2=1, ttd_u=self.td_pinch)
        self.condenser.set_attr(pr=1)

        # working fluid
        self.c15.set_attr(xi=self.x_basic, x=0, T=self.T_condenser, m=self.m_basic)
        self.c16.set_attr(p=self.p_medium)
        self.c7.set_attr(p=self.p_high)
        # starting value: the model does not converge without it
        self.c4.set_attr(T0=self.T_flue - 16)

        # flue gas
        self.c18.set_attr(fluid=FLUE_GAS, T=self.T_flue, p=self.p_flue, m=self.m_flue)

    def paper_streams(self):
        return [
            self.c1, self.c2, self.c3, self.c4, self.c5, self.c6, self.c7, self.c8, self.c9, self.c10,
            self.c11, self.c12, self.c13, self.c14, self.c15, self.c16, self.c18, self.c19, self.c20,
        ]

    def performance(self):
        return self._performance(
            [self.turbine_hp, self.turbine_lp], [self.pump1, self.pump2], [self.lp_evaporator, self.hp_evaporator]
        )


class KCS112a(KalinaCycle):
    """Double pressure cycle KCS 112a (Fig. 2c)."""

    def _create_network(self):
        self.nw = self._network()

        # components
        self.pump1 = Pump("pump1")
        self.pump2 = Pump("pump2")
        self.lt_regenerator = HeatExchanger("LT reg")
        self.ht_regenerator = HeatExchanger("HT reg")
        self.lp_evaporator = HeatExchanger("LP eva")
        self.hp_evaporator = HeatExchanger("HP eva")
        self.splitter = Splitter("split")
        self.separator1 = Desorber("sep1", vapor_state="outlet-equilibrium")
        self.separator2 = Desorber("sep2", vapor_state="outlet-equilibrium")
        self.turbine_hp = Turbine("tur2 HP inlet")
        self.turbine_lp = Turbine("tur2 LP inlet")
        self.turbine_outlet = Merge("tur2 outlet")
        self.valve1 = Valve("pv1")
        self.valve2 = Valve("pv2")
        self.mixer1 = Merge("mix1")
        self.mixer2 = Merge("mix2")
        self.cycle_closer = CycleCloser("cycle closer")
        self.condenser = SimpleHeatExchanger("con")
        self.flue_source = Source("flue gas in")
        self.flue_sink = Sink("flue gas out")

        # working fluid, stream numbers of Fig. 2c; 18' is the split stream
        # to pump2, "14 HP" and "14 LP" are the outlets of both turbine
        # inlets, 10m the mixer outlet in front of the cycle closer
        self.c15 = SolutionConnection(self.condenser, "out1", self.pump1, "in1", label="15", mixing_rule="nh3-water")
        self.c16 = SolutionConnection(self.pump1, "out1", self.lt_regenerator, "in2", label="16")
        self.c17 = SolutionConnection(self.lt_regenerator, "out2", self.splitter, "in1", label="17")
        self.c18 = SolutionConnection(self.splitter, "out1", self.lp_evaporator, "in2", label="18")
        self.c1 = SolutionConnection(self.lp_evaporator, "out2", self.separator1, "in1", label="1")
        self.c2 = SolutionConnection(self.separator1, "out2", self.ht_regenerator, "in2", label="2")
        self.c4 = SolutionConnection(self.ht_regenerator, "out2", self.turbine_lp, "in1", label="4")
        self.c3 = SolutionConnection(self.separator1, "out1", self.mixer1, "in2", label="3")
        self.c18p = SolutionConnection(self.splitter, "out2", self.pump2, "in1", label="18'")
        self.c19 = SolutionConnection(self.pump2, "out1", self.hp_evaporator, "in2", label="19")
        self.c11 = SolutionConnection(self.hp_evaporator, "out2", self.separator2, "in1", label="11")
        self.c12 = SolutionConnection(self.separator2, "out2", self.turbine_hp, "in1", label="12")
        self.c13 = SolutionConnection(self.separator2, "out1", self.ht_regenerator, "in1", label="13")
        self.c5 = SolutionConnection(self.ht_regenerator, "out1", self.valve1, "in1", label="5")
        self.c6 = SolutionConnection(self.valve1, "out1", self.mixer1, "in1", label="6")
        self.c7 = SolutionConnection(self.mixer1, "out1", self.lt_regenerator, "in1", label="7")
        self.c8 = SolutionConnection(self.lt_regenerator, "out1", self.valve2, "in1", label="8")
        self.c9 = SolutionConnection(self.valve2, "out1", self.mixer2, "in2", label="9")
        self.c14hp = SolutionConnection(self.turbine_hp, "out1", self.turbine_outlet, "in1", label="14 HP")
        self.c14lp = SolutionConnection(self.turbine_lp, "out1", self.turbine_outlet, "in2", label="14 LP")
        self.c14 = SolutionConnection(self.turbine_outlet, "out1", self.mixer2, "in1", label="14")
        self.c10m = SolutionConnection(self.mixer2, "out1", self.cycle_closer, "in1", label="10m")
        self.c10 = SolutionConnection(self.cycle_closer, "out1", self.condenser, "in1", label="10")
        self.nw.add_conns(
            self.c15, self.c16, self.c17, self.c18, self.c1, self.c2, self.c4, self.c3, self.c18p, self.c19,
            self.c11, self.c12, self.c13, self.c5, self.c6, self.c7, self.c8, self.c9, self.c14hp, self.c14lp,
            self.c14, self.c10m, self.c10,
        )

        # flue gas
        self.c20 = Connection(self.flue_source, "out1", self.hp_evaporator, "in1", label="20")
        self.c21 = Connection(self.hp_evaporator, "out1", self.lp_evaporator, "in1", label="21")
        self.c22 = Connection(self.lp_evaporator, "out1", self.flue_sink, "in1", label="22")
        self.nw.add_conns(self.c20, self.c21, self.c22)

        self.set_specifications()

    def set_specifications(self):
        # machines
        self.pump1.set_attr(eta_s=self.eta_pump)
        self.pump2.set_attr(eta_s=self.eta_pump)
        self.turbine_hp.set_attr(eta_s=self.eta_turbine)
        self.turbine_lp.set_attr(eta_s=self.eta_turbine)

        # separators and heat exchangers without pressure losses, the pinch
        # at the ends of Table 6; the LT reg is limited by the saturated
        # liquid at its cold outlet (17)
        self.separator1.set_attr(Q=0)
        self.separator2.set_attr(Q=0)
        self.lt_regenerator.set_attr(pr1=1, pr2=1)
        self.ht_regenerator.set_attr(pr1=1, pr2=1, ttd_u=self.td_pinch)
        self.lp_evaporator.set_attr(pr1=1, pr2=1, ttd_u=self.td_pinch)
        self.hp_evaporator.set_attr(pr1=1, pr2=1, ttd_u=self.td_pinch)
        self.condenser.set_attr(pr=1)

        # working fluid
        self.c15.set_attr(xi=self.x_basic, x=0, T=self.T_condenser, m=self.m_basic)
        self.c16.set_attr(p=self.p_medium)
        self.c17.set_attr(x=0)
        self.c18.set_attr(m=self.m_basic * (1 - self.split_ratio))
        self.c19.set_attr(p=self.p_high)

        # flue gas
        self.c20.set_attr(fluid=FLUE_GAS, T=self.T_flue, p=self.p_flue, m=self.m_flue)

    def paper_streams(self):
        return [
            self.c1, self.c2, self.c3, self.c4, self.c5, self.c6, self.c7, self.c8, self.c9, self.c10,
            self.c11, self.c12, self.c13, self.c14, self.c15, self.c16, self.c17, self.c18, self.c19,
            self.c20, self.c21, self.c22,
        ]

    def performance(self):
        return self._performance(
            [self.turbine_hp, self.turbine_lp], [self.pump1, self.pump2], [self.lp_evaporator, self.hp_evaporator]
        )


class KCS112b(KalinaCycle):
    """Double pressure cycle KCS 112b (Fig. 2d)."""

    def _create_network(self):
        self.nw = self._network()

        # components
        self.pump1 = Pump("pump1")
        self.pump2 = Pump("pump2")
        self.lt_regenerator = HeatExchanger("LT reg")
        self.ht_regenerator = HeatExchanger("HT reg")
        self.lp_evaporator = HeatExchanger("LP eva")
        self.hp_evaporator = HeatExchanger("HP eva")
        self.splitter = Splitter("split")
        self.separator1 = Desorber("sep1", vapor_state="outlet-equilibrium")
        self.separator2 = Desorber("sep2", vapor_state="outlet-equilibrium")
        self.turbine_hp = Turbine("tur2 HP inlet")
        self.turbine_lp = Turbine("tur2 LP inlet")
        self.turbine_outlet = Merge("tur2 outlet")
        self.valve1 = Valve("pv1")
        self.valve2 = Valve("pv2")
        self.mixer1 = Merge("mix1")
        self.mixer2 = Merge("mix2")
        self.cycle_closer = CycleCloser("cycle closer")
        self.condenser = SimpleHeatExchanger("con")
        self.flue_source = Source("flue gas in")
        self.flue_sink = Sink("flue gas out")

        # working fluid, stream numbers of Fig. 2d; 18' is the split stream
        # to pump2, "14 HP" and "14 LP" are the outlets of both turbine
        # inlets, 10m the mixer outlet in front of the cycle closer
        self.c15 = SolutionConnection(self.condenser, "out1", self.pump1, "in1", label="15", mixing_rule="nh3-water")
        self.c16 = SolutionConnection(self.pump1, "out1", self.lt_regenerator, "in2", label="16")
        self.c17 = SolutionConnection(self.lt_regenerator, "out2", self.splitter, "in1", label="17")
        self.c18 = SolutionConnection(self.splitter, "out1", self.lp_evaporator, "in2", label="18")
        self.c4 = SolutionConnection(self.lp_evaporator, "out2", self.ht_regenerator, "in2", label="4")
        self.c1 = SolutionConnection(self.ht_regenerator, "out2", self.separator1, "in1", label="1")
        self.c2 = SolutionConnection(self.separator1, "out2", self.turbine_lp, "in1", label="2")
        self.c3 = SolutionConnection(self.separator1, "out1", self.mixer1, "in2", label="3")
        self.c18p = SolutionConnection(self.splitter, "out2", self.pump2, "in1", label="18'")
        self.c19 = SolutionConnection(self.pump2, "out1", self.hp_evaporator, "in2", label="19")
        self.c11 = SolutionConnection(self.hp_evaporator, "out2", self.separator2, "in1", label="11")
        self.c12 = SolutionConnection(self.separator2, "out2", self.turbine_hp, "in1", label="12")
        self.c13 = SolutionConnection(self.separator2, "out1", self.ht_regenerator, "in1", label="13")
        self.c5 = SolutionConnection(self.ht_regenerator, "out1", self.valve1, "in1", label="5")
        self.c6 = SolutionConnection(self.valve1, "out1", self.mixer1, "in1", label="6")
        self.c7 = SolutionConnection(self.mixer1, "out1", self.lt_regenerator, "in1", label="7")
        self.c8 = SolutionConnection(self.lt_regenerator, "out1", self.valve2, "in1", label="8")
        self.c9 = SolutionConnection(self.valve2, "out1", self.mixer2, "in2", label="9")
        self.c14hp = SolutionConnection(self.turbine_hp, "out1", self.turbine_outlet, "in1", label="14 HP")
        self.c14lp = SolutionConnection(self.turbine_lp, "out1", self.turbine_outlet, "in2", label="14 LP")
        self.c14 = SolutionConnection(self.turbine_outlet, "out1", self.mixer2, "in1", label="14")
        self.c10m = SolutionConnection(self.mixer2, "out1", self.cycle_closer, "in1", label="10m")
        self.c10 = SolutionConnection(self.cycle_closer, "out1", self.condenser, "in1", label="10")
        self.nw.add_conns(
            self.c15, self.c16, self.c17, self.c18, self.c4, self.c1, self.c2, self.c3, self.c18p, self.c19,
            self.c11, self.c12, self.c13, self.c5, self.c6, self.c7, self.c8, self.c9, self.c14hp, self.c14lp,
            self.c14, self.c10m, self.c10,
        )

        # flue gas
        self.c20 = Connection(self.flue_source, "out1", self.hp_evaporator, "in1", label="20")
        self.c21 = Connection(self.hp_evaporator, "out1", self.lp_evaporator, "in1", label="21")
        self.c22 = Connection(self.lp_evaporator, "out1", self.flue_sink, "in1", label="22")
        self.nw.add_conns(self.c20, self.c21, self.c22)

        self.set_specifications()

    def set_specifications(self):
        # machines
        self.pump1.set_attr(eta_s=self.eta_pump)
        self.pump2.set_attr(eta_s=self.eta_pump)
        self.turbine_hp.set_attr(eta_s=self.eta_turbine)
        self.turbine_lp.set_attr(eta_s=self.eta_turbine)

        # separators and heat exchangers without pressure losses, the pinch
        # at the ends of Table 6; the LT reg is limited by the saturated
        # liquid at its cold outlet (17)
        self.separator1.set_attr(Q=0)
        self.separator2.set_attr(Q=0)
        self.lt_regenerator.set_attr(pr1=1, pr2=1)
        self.ht_regenerator.set_attr(pr1=1, pr2=1, ttd_l=self.td_pinch)
        self.lp_evaporator.set_attr(pr1=1, pr2=1, ttd_u=self.td_pinch)
        self.hp_evaporator.set_attr(pr1=1, pr2=1, ttd_u=self.td_pinch)
        self.condenser.set_attr(pr=1)

        # working fluid
        self.c15.set_attr(xi=self.x_basic, x=0, T=self.T_condenser, m=self.m_basic)
        self.c16.set_attr(p=self.p_medium)
        self.c17.set_attr(x=0)
        self.c18.set_attr(m=self.m_basic * (1 - self.split_ratio))
        self.c19.set_attr(p=self.p_high)

        # flue gas
        self.c20.set_attr(fluid=FLUE_GAS, T=self.T_flue, p=self.p_flue, m=self.m_flue)

    def paper_streams(self):
        return [
            self.c1, self.c2, self.c3, self.c4, self.c5, self.c6, self.c7, self.c8, self.c9, self.c10,
            self.c11, self.c12, self.c13, self.c14, self.c15, self.c16, self.c17, self.c18, self.c19,
            self.c20, self.c21, self.c22,
        ]

    def performance(self):
        return self._performance(
            [self.turbine_hp, self.turbine_lp], [self.pump1, self.pump2], [self.lp_evaporator, self.hp_evaporator]
        )

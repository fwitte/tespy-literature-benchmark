"""Kalina cycle of the Unterhaching geothermal plant as a ModelTemplate.

Dawo, Wieland, Spliethoff (2019), Kalina power plant part load modeling,
Energy 174, 625-637, flowsheet Fig. 2a. The connections carry the stream
numbers of the paper (:code:`c1` ... :code:`c10`, brine :code:`cA`,
:code:`cB`).

Topology of Fig. 2a: pump (10 - 1), cold side of the recuperator (1 - 2),
cold side of the evaporator (2 - 3), which is heated by the brine (A - B),
separator with the vapor (4) to the turbine (4 - 5) and the liquid (6) to
the throttle (6 - 7), mixer of both streams (8), hot side of the
recuperator (8 - 9), condenser (9 - 10).

Specifications of the design at the maximum operating point MP:

- isentropic efficiency of pump and turbine,
- adiabatic separator,
- pressure losses of Table 3: both sides of evaporator and recuperator,
  condenser, mixing point,
- working fluid: NH3 mass fraction, saturated liquid and pressure at the
  condenser outlet (10), mass flow (1), evaporator outlet temperature (3),
  live steam pressure (4), recuperator outlet temperature (9),
- brine: temperature, pressure and mass flow at the inlet (A).

Mapping to TESPy:

- working fluid: :code:`SolutionConnection` with the IAPWS G4-01 pair
  "nh3-water",
- separator: adiabatic :code:`Desorber` (:code:`Q=0`) with the vapor in
  equilibrium with the leaving liquid, i.e. an isothermal, isobaric flash,
- mixing point pressure loss (Table 3): :code:`Valve` after the
  :code:`Merge`,
- condenser: :code:`SimpleHeatExchanger` with saturated liquid outlet, the
  cooling water is not modelled,
- the cycle closer sits between the mixer and the mixing point loss, the
  NH3 mass fraction 0.89 is set on the condenser outlet. The cycle closer
  does not equate the composition, which removes the redundant NH3 balance
  of the closed loop, and the branch from the cycle closer to the separator
  has a fixed composition. Both are needed: the vapor mass fraction
  specification at the condenser outlet is refused on a connection with
  variable composition.

Part load: solve the design at the maximum operating point, keep it with
:py:meth:`KalinaUnterhaching.store_design`, switch to the specifications of
one model variant of Table 4 (:code:`set_part_load_*`), then set an
operating point (:py:meth:`KalinaUnterhaching.set_operating_point`) and
solve in offdesign mode with :code:`design_path=model.design`.
"""
import math
import warnings

import numpy as np

from tespy.components import CycleCloser
from tespy.components import Desorber
from tespy.components import HeatExchanger
from tespy.components import Merge
from tespy.components import Pump
from tespy.components import SimpleHeatExchanger
from tespy.components import Sink
from tespy.components import Source
from tespy.components import Turbine
from tespy.components import Valve
from tespy.connections import Connection
from tespy.connections import SolutionConnection
from tespy.models.template import ModelTemplate
from tespy.networks import Network
from tespy.tools import UserDefinedEquation
from tespy.tools.characteristics import CharLine

from reference_kalina import STATES
from reference_kalina import pressure_level

warnings.filterwarnings("ignore", message="The absorption cycle modeling")

W_NH3 = 0.89
ETA_TURBINE = 0.6618
ETA_PUMP = 0.8
T3 = 119.98
P4 = 18.7
# Table 2, the maximum operating point with more digits than Table 6
BRINE_MP = {"T": 123.9, "p": 9.1, "m": 121.7}
M1_MP = 29.2
# Table 3, pressure losses in bar
DP_MIXING = 0.1705
DP_CONDENSER = 0.0597
DP_RECUPERATOR_HOT = 0.23
DP_RECUPERATOR_COLD = 0.3091
DP_EVAPORATOR_HOT = 0.6832
DP_EVAPORATOR_COLD = 1.342
# Eq. 1, turbine efficiency polynomial
A00, A10, A01, A20, A11 = -0.0429, 1.781, 0.2718, -0.5579, -0.4609
# Eq. 8, exponents of the UA power law: evaporator, recuperator
EXPONENTS_LITERATURE = (0.8, 0.8)
EXPONENTS_FITTED = (1.12, 1.16)
# range of the characteristic lines (ratio to the design value)
CHAR_X = np.linspace(0.05, 2, 196)


def eq1_factor(m_ratio, p_ratio):
    return A00 + A10 * m_ratio + A01 * p_ratio + A20 * m_ratio ** 2 + A11 * m_ratio * p_ratio


def lmtd(dt_a, dt_b):
    if abs(dt_a - dt_b) < 1e-9:
        return dt_a
    return (dt_a - dt_b) / math.log(dt_a / dt_b)


def power_law_func(ude):
    r"""Heat transfer with :math:`UA = UA_D \cdot (\dot m/\dot m_D)^a`
    (Eq. 8) and the logarithmic mean temperature difference (Eq. 9, 10),
    :math:`\dot m` is the working fluid mass flow."""
    hot_in, hot_out, cold_in, cold_out, m_conn = ude.conns
    Q = hot_in.m.val_SI * (hot_in.h.val_SI - hot_out.h.val_SI)
    dt_a = hot_in.calc_T() - cold_out.calc_T()
    dt_b = hot_out.calc_T() - cold_in.calc_T()
    ratio = m_conn.m.val_SI / ude.params["m_design"]
    return Q - ude.params["UA_design"] * ratio ** ude.params["exponent"] * lmtd(dt_a, dt_b)


def power_law_dependents(ude):
    hot_in, hot_out, cold_in, cold_out, m_conn = ude.conns
    conns = [hot_in, hot_out, cold_in, cold_out]
    return {
        "scalars": [[hot_in.m, m_conn.m] + [v for c in conns for v in (c.p, c.h)]],
        "vectors": [{c.fluid: c.fluid.is_var for c in conns if c.fluid.is_var}],
    }


class KalinaUnterhaching(ModelTemplate):
    """Kalina cycle KCS-34 of the Unterhaching plant."""

    def _parameter_lookup(self):
        return {
            "T brine": ["Connections", "A", "T"],
            "p brine": ["Connections", "A", "p"],
            "m brine": ["Connections", "A", "m"],
            "p10": ["Connections", "10", "p"],
            "P turbine": {"get": lambda: -self.turbine.P.val},
        }

    def _create_network(self):
        self.nw = Network(iterinfo=False)
        self.nw.units.set_defaults(
            temperature="degC", pressure="bar", pressure_difference="bar",
            enthalpy="kJ/kg", power="kW", heat="kW"
        )

        # components
        self.pump = Pump("pump")
        self.recuperator = HeatExchanger("recuperator")
        self.evaporator = HeatExchanger("evaporator")
        self.separator = Desorber("separator", vapor_state="outlet-equilibrium")
        self.turbine = Turbine("turbine")
        self.throttle = Valve("throttle")
        self.mixer = Merge("mixer")
        self.cycle_closer = CycleCloser("cycle closer")
        self.mixing_loss = Valve("mixing point loss")
        self.condenser = SimpleHeatExchanger("condenser")
        self.brine_source = Source("brine in")
        self.brine_sink = Sink("brine out")

        # working fluid, stream numbers of Fig. 2a; 8m and 8c are the mixer
        # outlet in front of and behind the cycle closer
        self.c1 = SolutionConnection(self.pump, "out1", self.recuperator, "in2", label="1")
        self.c2 = SolutionConnection(self.recuperator, "out2", self.evaporator, "in2", label="2")
        self.c3 = SolutionConnection(self.evaporator, "out2", self.separator, "in1", label="3")
        self.c4 = SolutionConnection(self.separator, "out2", self.turbine, "in1", label="4")
        self.c5 = SolutionConnection(self.turbine, "out1", self.mixer, "in1", label="5")
        self.c6 = SolutionConnection(self.separator, "out1", self.throttle, "in1", label="6")
        self.c7 = SolutionConnection(self.throttle, "out1", self.mixer, "in2", label="7")
        self.c8m = SolutionConnection(self.mixer, "out1", self.cycle_closer, "in1", label="8m")
        self.c8c = SolutionConnection(self.cycle_closer, "out1", self.mixing_loss, "in1", label="8c")
        self.c8 = SolutionConnection(self.mixing_loss, "out1", self.recuperator, "in1", label="8")
        self.c9 = SolutionConnection(self.recuperator, "out1", self.condenser, "in1", label="9")
        self.c10 = SolutionConnection(self.condenser, "out1", self.pump, "in1", label="10", mixing_rule="nh3-water")
        self.nw.add_conns(
            self.c1, self.c2, self.c3, self.c4, self.c5, self.c6, self.c7, self.c8m, self.c8c,
            self.c8, self.c9, self.c10,
        )

        # brine (A, B)
        self.cA = Connection(self.brine_source, "out1", self.evaporator, "in1", label="A")
        self.cB = Connection(self.evaporator, "out1", self.brine_sink, "in1", label="B")
        self.nw.add_conns(self.cA, self.cB)

        self.set_specifications()

    def set_specifications(self):
        """Design at the maximum operating point MP."""
        # machines
        self.pump.set_attr(eta_s=ETA_PUMP)
        self.turbine.set_attr(eta_s=ETA_TURBINE)

        # separator, heat exchangers and pressure losses of Table 3. The
        # throttle carries no specification, its outlet pressure is the
        # pressure of the mixer.
        self.separator.set_attr(Q=0)
        self.evaporator.set_attr(dp1=DP_EVAPORATOR_HOT, dp2=DP_EVAPORATOR_COLD)
        self.recuperator.set_attr(dp1=DP_RECUPERATOR_HOT, dp2=DP_RECUPERATOR_COLD)
        self.condenser.set_attr(dp=DP_CONDENSER)
        self.mixing_loss.set_attr(dp=DP_MIXING)

        # working fluid
        self.c1.set_attr(m=M1_MP)
        self.c3.set_attr(T=T3)
        self.c4.set_attr(p=P4)
        # T9 rather than T2: the measured recuperator balance does not close
        # (hot side 12.4 MW, cold side 16.7 MW) and state 2 is two-phase
        # with about 67 kJ/kg per K, so the 1 K rounding of T2 alone moves
        # the duty by 2 MW
        self.c9.set_attr(T=STATES.loc[("MP", "9"), "T"])
        self.c10.set_attr(xi=W_NH3, x=0, p=STATES.loc[("MP", "10"), "p"])

        # brine
        self.cA.set_attr(fluid={"water": 1}, T=BRINE_MP["T"], p=BRINE_MP["p"], m=BRINE_MP["m"])

    # -- part load ------------------------------------------------------------

    def store_design(self):
        """Keep the solved design: the saved network for the offdesign
        solves and the values the part-load specifications refer to."""
        self.design = self.nw.save()
        self.m1_design = self.c1.m.val_SI
        self.p5_design = self.c5.p.val
        self.p9_design = self.c9.p.val
        self.UA_design = (self.evaporator.UA.val_SI, self.recuperator.UA.val_SI)

    def _release_design_specifications(self):
        """The working fluid mass flow follows from T3 (control), the
        recuperator and the condensation pressure from the part-load
        model."""
        self.c1.set_attr(m=None)
        self.c9.set_attr(T=None)
        self.c10.set_attr(p=None)

    def _add_power_laws(self, exponents):
        """UA of evaporator and recuperator over the working fluid mass flow
        (Eq. 8) with the exponents of the two heat exchangers."""
        self.power_law_evaporator = UserDefinedEquation(
            "evaporator UA power law", power_law_func, dependents=power_law_dependents,
            conns=[self.cA, self.cB, self.c2, self.c3, self.c1],
            params={"UA_design": self.UA_design[0], "m_design": self.m1_design, "exponent": exponents[0]},
        )
        self.power_law_recuperator = UserDefinedEquation(
            "recuperator UA power law", power_law_func, dependents=power_law_dependents,
            conns=[self.c8, self.c9, self.c1, self.c2, self.c1],
            params={"UA_design": self.UA_design[1], "m_design": self.m1_design, "exponent": exponents[1]},
        )
        self.nw.add_ude(self.power_law_evaporator, self.power_law_recuperator)

    def set_part_load_design_point(self):
        """Design point model: constant turbine efficiency and outlet
        pressure, constant UA of both heat exchangers."""
        self._release_design_specifications()

        # heat exchangers: UA of the design
        self.evaporator.set_attr(offdesign=["UA"])
        self.recuperator.set_attr(offdesign=["UA"])

        # turbine: the efficiency of the design stays, outlet pressure of the
        # design
        self.c5.set_attr(p=self.p5_design)

        # specifications of set_operating_point
        self.pressure_levels = False
        self.efficiency_polynomial = False

    def set_part_load_literature(self):
        """Literature model: Gabbrielli efficiency (Eq. 4), Stodola cone
        law (Eq. 7), UA power law with exponent 0.8 (Eq. 8)."""
        self._release_design_specifications()
        self._add_power_laws(EXPONENTS_LITERATURE)

        # turbine: efficiency over the volumetric flow ratio, cone law for
        # the pressures
        gabbrielli = CharLine(CHAR_X, np.sin(0.5 * np.pi * CHAR_X ** 0.1))
        self.turbine.set_attr(
            eta_s=None, offdesign=["eta_s_char", "cone"],
            eta_s_char={"char_func": gabbrielli, "param": "v"},
        )

        # specifications of set_operating_point
        self.pressure_levels = False
        self.efficiency_polynomial = False

    def set_part_load_model4(self):
        """Model-4: efficiency polynomial Eq. 1, constant turbine outlet
        pressure, UA power law with the fitted exponents."""
        self._release_design_specifications()
        self._add_power_laws(EXPONENTS_FITTED)

        # turbine: the efficiency polynomial is set with the operating
        # point, outlet pressure of the design
        self.turbine.set_attr(eta_s=None, offdesign=["eta_s_char"])
        self.c5.set_attr(p=self.p5_design)

        # specifications of set_operating_point
        self.pressure_levels = False
        self.efficiency_polynomial = True

    def set_part_load_model5(self):
        """Model-5: as Model-4, with the condensation pressure p9 at the
        discretised pressure level of Section 4.2."""
        self._release_design_specifications()
        self._add_power_laws(EXPONENTS_FITTED)

        # turbine: the efficiency polynomial and the condensation pressure
        # level are set with the operating point
        self.turbine.set_attr(eta_s=None, offdesign=["eta_s_char"])

        # specifications of set_operating_point
        self.pressure_levels = True
        self.efficiency_polynomial = True

    def set_operating_point(self, point):
        """Brine conditions of a point of Table 6 (MP from Table 2) and the
        specifications of the part-load model that depend on the point."""
        # brine
        if point == "MP":
            self.cA.set_attr(T=BRINE_MP["T"], p=BRINE_MP["p"], m=BRINE_MP["m"])
        else:
            brine = STATES.loc[(point, "A")]
            self.cA.set_attr(T=brine["T"], p=brine["p"], m=brine["m"])

        # condensation pressure level (Model-5)
        p_ratio = 1.0
        if self.pressure_levels:
            p9 = pressure_level(STATES.loc[(point, "9"), "p"])
            self.c9.set_attr(p=p9)
            p_ratio = p9 / self.p9_design

        # turbine efficiency polynomial Eq. 1 (Model-4, Model-5)
        if self.efficiency_polynomial:
            # eta_s_char multiplies the design efficiency; the turbine mass
            # flow ratio equals the working fluid mass flow ratio because
            # T3, p3 and the composition at the separator are fixed
            self.turbine.set_attr(eta_s_char={
                "char_func": CharLine(CHAR_X, eq1_factor(CHAR_X, p_ratio)), "param": "m",
            })

    # -- results --------------------------------------------------------------

    def results(self, point):
        """Turbine power in kW and working fluid mass flow in kg/s with the
        index of the reference (table, point, item, quantity)."""
        return {
            ("power", point, "turbine", "P"): -self.turbine.P.val,
            ("state", point, "1", "m"): self.c1.m.val,
        }

"""Single-effect LiBr-water absorption chiller after Schifflechner et al.
(2023), section 2.2. :code:`ChillerBlock` is the chiller inside a network,
:code:`AbsorptionChiller` the chiller on its own, heated by water.

Topology of Fig. 3 of the paper:

- Rich solution: absorber outlet (1), solution pump (1 - 2), cold side of
  the solution heat exchanger (2 - 2p), desorber.
- Poor solution: desorber outlet (7), hot side of the solution heat
  exchanger (7 - 7p), solution valve (7p - 8), absorber.
- Refrigerant: vapor from the desorber (3), condenser (3 - 4), hot side of
  the refrigerant heat exchanger (4 - 4p), refrigerant valve (4p - 5),
  evaporator (5 - 6), cold side of the refrigerant heat exchanger (6 - 6p),
  absorber.
- Heating fluid: through the second side of the desorber.

Specifications of the chiller (section 2.2 of the paper):

- no pressure losses,
- cooling capacity of the evaporator,
- saturated liquid behind the condenser and saturated vapor behind the
  evaporator at their temperatures,
- temperatures of the solution at the absorber and at the desorber outlet,
- effectiveness of the refrigerant heat exchanger on its cold side and of
  the solution heat exchanger on the rich solution (user defined
  equation),
- isentropic efficiency of the solution pump.

:code:`AbsorptionChiller` in addition: pressure of the heating water, no
pressure loss and the minimum temperature difference at both ends of the
desorber.
"""
from tespy.components import Absorber
from tespy.components import CycleCloser
from tespy.components import HeatedDesorber
from tespy.components import HeatExchanger
from tespy.components import Pump
from tespy.components import SimpleHeatExchanger
from tespy.components import Sink
from tespy.components import Source
from tespy.components import Valve
from tespy.connections import Connection
from tespy.connections import SolutionConnection
from tespy.models.template import ModelTemplate
from tespy.networks import Network
from tespy.tools import UserDefinedEquation
from tespy.tools.fluid_properties.solutions import get_solution_pair

from reference_trigeneration import CHILLER
from reference_trigeneration import PLANT


def effectiveness_func(ude):
    """Effectiveness of the solution heat exchanger on the rich solution
    (Table 1 of the paper): its enthalpy rise over the one up to the
    temperature of the poor solution. The rich solution stays liquid as in
    the paper, also if it leaves above its bubble point (desorber
    temperatures above about 87 degC), so both enthalpies are the ones of
    the liquid.

    The effectiveness parameters of the heat exchanger are not used: their
    largest possible enthalpy rise includes the desorption that would start
    below the temperature of the poor solution."""
    rich_in, rich_out, poor_in = ude.conns
    pair = get_solution_pair(rich_out.mixing_rule)
    w = pair.key_fraction(rich_out.fluid_data)
    h_max = pair.h_pQ(pair.p_bubble(poor_in.calc_T(), w), 0, w)
    h_in = rich_in.h.val_SI
    return rich_out.h.val_SI - h_in - ude.params["eta"] * (h_max - h_in)


def effectiveness_dependents(ude):
    return {
        "scalars": [[v for c in ude.conns for v in (c.p, c.h)]],
        "vectors": [{c.fluid: c.fluid.is_var for c in ude.conns}],
    }


class ChillerBlock:
    """Components and connections of the chiller in a network, with the
    state numbers of Fig. 3 of the paper: rich solution 1 (absorber
    outlet), 2 (pump outlet), 2p (desorber inlet), poor solution 7
    (desorber outlet), 7p, 8 (absorber inlet), refrigerant 3 (vapor), 4
    (condensate), 4p, 5 (evaporator inlet), 6 (evaporator outlet), 6p. The
    connection labels carry the prefix "ac".

    The heating fluid is connected to :code:`in2` and :code:`out2` of
    :code:`desorber` by the model that uses the block."""

    def __init__(self, nw):
        self.nw = nw

        # components
        self.desorber = HeatedDesorber("desorber")
        self.condenser = SimpleHeatExchanger("chiller condenser")
        self.rhex = HeatExchanger("refrigerant heat exchanger")
        self.refrigerant_valve = Valve("refrigerant valve")
        self.evaporator = SimpleHeatExchanger("chiller evaporator")
        self.absorber = Absorber("absorber")
        self.closer = CycleCloser("solution cycle closer")
        self.pump = Pump("solution pump")
        self.shex = HeatExchanger("solution heat exchanger")
        self.solution_valve = Valve("solution valve")

        # solution, state numbers of Fig. 3
        self.rich_0 = SolutionConnection(
            self.absorber, "out1", self.closer, "in1", label="ac 1 absorber", mixing_rule="libr-water"
        )
        self.rich_1 = SolutionConnection(self.closer, "out1", self.pump, "in1", label="ac 1")
        self.rich_2 = SolutionConnection(self.pump, "out1", self.shex, "in2", label="ac 2")
        self.rich_2p = SolutionConnection(self.shex, "out2", self.desorber, "in1", label="ac 2p")
        self.poor_7 = SolutionConnection(self.desorber, "out1", self.shex, "in1", label="ac 7")
        self.poor_7p = SolutionConnection(self.shex, "out1", self.solution_valve, "in1", label="ac 7p")
        self.poor_8 = SolutionConnection(self.solution_valve, "out1", self.absorber, "in1", label="ac 8")
        nw.add_conns(
            self.rich_0, self.rich_1, self.rich_2, self.rich_2p, self.poor_7, self.poor_7p, self.poor_8,
        )

        # refrigerant
        self.refrigerant_3 = Connection(self.desorber, "out3", self.condenser, "in1", label="ac 3")
        self.refrigerant_4 = Connection(self.condenser, "out1", self.rhex, "in1", label="ac 4")
        self.refrigerant_4p = Connection(self.rhex, "out1", self.refrigerant_valve, "in1", label="ac 4p")
        self.refrigerant_5 = Connection(self.refrigerant_valve, "out1", self.evaporator, "in1", label="ac 5")
        self.refrigerant_6 = Connection(self.evaporator, "out1", self.rhex, "in2", label="ac 6")
        self.refrigerant_6p = Connection(self.rhex, "out2", self.absorber, "in2", label="ac 6p")
        nw.add_conns(
            self.refrigerant_3, self.refrigerant_4, self.refrigerant_4p, self.refrigerant_5,
            self.refrigerant_6, self.refrigerant_6p,
        )

    def set_specifications(self):
        """Assumptions of section 2.2 of the paper. The heating fluid side
        of the desorber is specified by the model that uses the block."""
        # solution pump
        self.pump.set_attr(eta_s=CHILLER["eta_pump"])

        # heat exchangers: no pressure losses, the effectiveness of the
        # solution heat exchanger is a user defined equation
        self.condenser.set_attr(dp=0)
        self.evaporator.set_attr(dp=0, Q=CHILLER["Q_evaporator"])
        self.rhex.set_attr(dp1=0, dp2=0, eff_cold=CHILLER["eta_RHEX"])
        self.shex.set_attr(dp1=0, dp2=0)
        self.shex_effectiveness = UserDefinedEquation(
            "solution heat exchanger effectiveness", effectiveness_func, effectiveness_dependents,
            conns=[self.rich_2, self.rich_2p, self.poor_7], params={"eta": CHILLER["eta_SHEX"]}
        )
        self.nw.add_ude(self.shex_effectiveness)

        # solution: the cycle closer does not close the variable composition
        self.rich_0.set_attr(T=CHILLER["T_absorber"])
        self.rich_1.set_attr(fluid_balance=True)
        self.poor_7.set_attr(T=CHILLER["T_desorber"])

        # refrigerant
        self.refrigerant_3.set_attr(fluid={"H2O": 1})
        self.refrigerant_4.set_attr(x=0, T=CHILLER["T_condenser"])
        self.refrigerant_6.set_attr(x=1, T=CHILLER["T_evaporator"])

    def heat_input(self):
        """Heat taken from the heating fluid in W."""
        return -self.desorber.Q.val_SI

    def cop(self):
        """Cooling over heat input and pump power (Eq. 1)."""
        return self.evaporator.Q.val_SI / (self.heat_input() + self.pump.P.val_SI)

    def results(self):
        """Heat flows in kW and pump power in W."""
        return {
            "Q_evaporator": self.evaporator.Q.val_SI / 1e3,
            "Q_condenser": self.condenser.Q.val_SI / 1e3,
            "Q_absorber": self.absorber.Q.val_SI / 1e3,
            "W_pump": self.pump.P.val_SI,
        }


class AbsorptionChiller(ModelTemplate):
    """The chiller on its own, heated by water that enters and leaves the
    desorber with the minimum temperature difference."""

    def _parameter_lookup(self):
        return {
            "T desorber": ["Connections", "ac 7", "T"],
            "T absorber": ["Connections", "ac 1 absorber", "T"],
            "T condenser": ["Connections", "ac 4", "T"],
            "T evaporator": ["Connections", "ac 6", "T"],
            "Q evaporator": ["Components", "chiller evaporator", "Q"],
            "Q desorber": {"set": lambda value: self.chiller.desorber.set_attr(Q=-value)},
            "eta SHEX": {"set": lambda value: self.chiller.shex_effectiveness.params.update(eta=value)},
            "eta RHEX": ["Components", "refrigerant heat exchanger", "eff_cold"],
            "COP": {"get": lambda: self.chiller.cop()},
        }

    def _create_network(self):
        self.nw = Network(iterinfo=False)
        self.nw.units.set_defaults(
            temperature="degC", pressure="kPa", enthalpy="kJ/kg", power="kW", heat="kW"
        )

        # block: chiller with the states "ac 1" to "ac 8"
        self.chiller = ChillerBlock(self.nw)

        # components
        self.heat_source = Source("heat source")
        self.heat_sink = Sink("heat sink")

        # heating water through the desorber
        self.heating_in = Connection(self.heat_source, "out1", self.chiller.desorber, "in2", label="heating in")
        self.heating_out = Connection(self.chiller.desorber, "out2", self.heat_sink, "in1", label="heating out")
        self.nw.add_conns(self.heating_in, self.heating_out)

        self.set_specifications()

    def set_specifications(self):
        # chiller
        self.chiller.set_specifications()

        # desorber: the heating water enters and leaves with the minimum
        # temperature difference, no pressure loss
        self.chiller.desorber.set_attr(dp2=0, ttd_u=PLANT["td_min"], ttd_l=PLANT["td_min"])

        # heating water
        self.heating_in.set_attr(fluid={"water": 1}, p=PLANT["p_brine"])

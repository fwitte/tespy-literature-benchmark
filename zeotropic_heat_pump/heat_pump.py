"""Simple heat pump with pure and zeotropic working fluids after Zühlsdorf
et al. (2017).

Topology of Fig. 1 of the paper: compressor (1 - 2), heat sink heat
exchanger (desuperheater, condenser and subcooler in one counter flow heat
exchanger, 2 - 5), throttling valve (5 - 6), heat source heat exchanger
(evaporator and superheater, 6 - 1). Heat sink and heat source are water.

Specifications:

- isentropic efficiency of the compressor,
- no pressure losses in the heat exchangers,
- superheating at the compressor inlet (1); for the fluids with wet
  compression (:code:`saturated_discharge=True`) instead the user defined
  equation that the isentropic compression ends on the dew line,
- subcooling to the pinch above the heat sink inlet (5),
- heat sink heat exchanger: pinch inside the heat exchanger without its
  cold end (user defined equation), sets the condensation pressure,
- heat source heat exchanger: pinch inside the heat exchanger, with
  :code:`saturated_discharge=True` at the heat source inlet, sets the
  evaporation pressure,
- heat sink: inlet state, mass flow and outlet temperature,
- heat source: inlet state and outlet temperature.
"""
from tespy.components import Compressor
from tespy.components import CycleCloser
from tespy.components import SectionedHeatExchanger
from tespy.components import Sink
from tespy.components import Source
from tespy.components import Valve
from tespy.connections import Connection
from tespy.models import ModelTemplate
from tespy.networks import Network
from tespy.tools import UserDefinedEquation

WATER = {"water": 1}


def mixture(components, back_end):
    """Name of a CoolProp mixture for TESPy from its composition in mass
    fractions."""
    parts = "&".join(f"{name}[{x}]" for name, x in components.items())
    return f"{back_end}::{parts}|mass"


def dry_compression_func(ude):
    """Entropy at the compressor inlet equal to that of saturated vapour at
    the outlet pressure: the isentropic compression ends on the dew line."""
    inl, outl = ude.conns
    wrapper = inl.fluid.wrapper[next(iter(inl.fluid.val))]
    p = outl.p.val_SI
    return inl.calc_s() - wrapper.s_ph(p, wrapper.h_pQ(p, 1))


def dry_compression_dependents(ude):
    inl, outl = ude.conns
    return [inl.p, inl.h, outl.p]


def internal_pinch_func(ude):
    """Minimum temperature difference of the heat sink heat exchanger
    without its cold end, where the subcooling specification already fixes
    the temperature difference."""
    exchanger = ude.comps[0]
    T_hot, T_cold = exchanger._get_T_at_steps(exchanger._assign_steps())
    return ude.params["pinch"] - min((T_hot - T_cold)[1:])


def internal_pinch_dependents(ude):
    return ude.comps[0].td_pinch_dependents()


class HeatPump(ModelTemplate):
    """Heat pump with the boundary conditions of section 2.1 of the paper."""

    working_fluid = "Propylene"
    T_source_in = 40.0
    T_source_out = 35.0
    T_sink_in = 40.0
    T_sink_out = 80.0
    pinch = 5.0
    superheating = 5.0
    # fluids with wet compression at the minimum superheating: superheating
    # raised until the isentropic compression ends as saturated vapour
    saturated_discharge = False
    eta_compressor = 0.8
    sections = 50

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
            power="kW", heat="kW",
        )

        # components
        self.compressor = Compressor("compressor")
        self.condenser = SectionedHeatExchanger("heat sink heat exchanger")
        self.valve = Valve("throttling valve")
        self.evaporator = SectionedHeatExchanger("heat source heat exchanger")
        self.closer = CycleCloser("cycle closer")
        self.sink_inlet = Source("sink in")
        self.sink_outlet = Sink("sink out")
        self.source_inlet = Source("source in")
        self.source_outlet = Sink("source out")

        # working fluid, state numbers of Fig. 1
        self.c1 = Connection(self.closer, "out1", self.compressor, "in1", label="1")
        self.c2 = Connection(self.compressor, "out1", self.condenser, "in1", label="2")
        self.c5 = Connection(self.condenser, "out1", self.valve, "in1", label="5")
        self.c6 = Connection(self.valve, "out1", self.evaporator, "in2", label="6")
        self.c0 = Connection(self.evaporator, "out2", self.closer, "in1", label="1 closing")
        self.nw.add_conns(self.c1, self.c2, self.c5, self.c6, self.c0)

        # heat sink and heat source
        self.sink_in = Connection(self.sink_inlet, "out1", self.condenser, "in2", label="sink in")
        self.sink_out = Connection(self.condenser, "out2", self.sink_outlet, "in1", label="sink out")
        self.source_in = Connection(self.source_inlet, "out1", self.evaporator, "in1", label="source in")
        self.source_out = Connection(self.evaporator, "out1", self.source_outlet, "in1", label="source out")
        self.nw.add_conns(self.sink_in, self.sink_out, self.source_in, self.source_out)

        self.set_specifications()

    def set_specifications(self):
        # compressor. The valve carries no specification.
        self.compressor.set_attr(eta_s=self.eta_compressor)

        # working fluid: superheating, or the isentropic compression ends on
        # the dew line
        self.c1.set_attr(fluid={self.working_fluid: 1})
        if self.saturated_discharge:
            self.dry_compression = UserDefinedEquation(
                "dry compression", dry_compression_func, dry_compression_dependents,
                conns=[self.c1, self.c2]
            )
            self.nw.add_ude(self.dry_compression)
        else:
            self.c1.set_attr(td_dew=self.superheating)
        # subcooling down to the pinch above the heat sink inlet: the cold end
        # is at the pinch for every pressure, td_pinch would not fix the
        # pressure of fluids with the second pinch at the dew point
        self.c5.set_attr(T=self.T_sink_in + self.pinch)

        # heat sink heat exchanger with the pinch inside
        self.condenser.set_attr(dp1=0, dp2=0, num_sections=self.sections)
        self.internal_pinch = UserDefinedEquation(
            "internal pinch", internal_pinch_func, internal_pinch_dependents,
            comps=[self.condenser], params={"pinch": self.pinch}
        )
        self.nw.add_ude(self.internal_pinch)

        # heat source heat exchanger: pinch inside, with the raised
        # superheating at the heat source inlet
        if self.saturated_discharge:
            self.evaporator.set_attr(dp1=0, dp2=0, num_sections=self.sections, ttd_u=self.pinch)
        else:
            self.evaporator.set_attr(dp1=0, dp2=0, num_sections=self.sections, td_pinch=self.pinch)

        # heat sink and heat source
        self.sink_in.set_attr(fluid=WATER, p=5, T=self.T_sink_in, m=1)
        self.sink_out.set_attr(T=self.T_sink_out)
        self.source_in.set_attr(fluid=WATER, p=5, T=self.T_source_in)
        self.source_out.set_attr(T=self.T_source_out)

    # -- results --------------------------------------------------------------

    def performance(self):
        """COP, evaporation and condensation pressure."""
        return {
            "COP": abs(self.condenser.Q.val) / self.compressor.P.val,
            "p_evaporation": self.c6.p.val, "p_condensation": self.c2.p.val,
        }

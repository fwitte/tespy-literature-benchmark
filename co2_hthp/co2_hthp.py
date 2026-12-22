"""Transcritical CO2 high temperature heat pump for process steam after
Steinberg, Glos et al. (2025).

Topology of Fig. 2 of the paper:

- Version 1 (:py:class:`CO2HeatPump`): compressor (1 - 2), heat sink in
  three parts (superheater, evaporator and economizer of the process steam,
  2 - 5, here one counter flow heat exchanger), hot side of the internal heat exchanger (5 - 6),
  turbine into the two-phase region (6 - 7), evaporator with the heat source
  (7 - 8), cold side of the internal heat exchanger (8 - 1).
- Version 2 (:py:class:`CO2HeatPumpBypass`): the working fluid is split
  behind the evaporator of the process steam (4), one part flows through
  the economizer (4 - 5), the other part through the internal heat
  exchanger (4 - 6), both are mixed in front of the turbine. The heat sink
  has two heat exchangers: the economizer and one for the evaporator and
  the superheater of the process steam.
- Version 3 is version 2 with a throttle instead of the turbine
  (:code:`expander="throttle"`).

The working fluid is CO2, the heat sink is water that is pumped to the steam
pressure, the heat source is water.

Specifications of all versions:

- isentropic efficiency of compressor, turbine and feed water pump,
- relative pressure loss of the working fluid in every heat exchanger
  passage, no pressure loss of the water,
- pinch inside the internal heat exchanger,
- evaporator: pinch at both ends,
- vapour content behind the turbine or, if :code:`p_high` is given, the
  high pressure,
- heat sink: inlet state and mass flow, pressure and temperature of the
  steam,
- heat source: inlet state and outlet temperature.

Without bypass in addition the pinch inside the heat sink heat exchanger.
With bypass in addition the temperature difference at the cold end of the
steam evaporator, boiling water behind the economizer and the pinch inside
the economizer without its hot end (user defined equation).
"""
from tespy.components import Compressor
from tespy.components import CycleCloser
from tespy.components import HeatExchanger
from tespy.components import Merge
from tespy.components import Pump
from tespy.components import SectionedHeatExchanger
from tespy.components import Sink
from tespy.components import Source
from tespy.components import Splitter
from tespy.components import Turbine
from tespy.components import Valve
from tespy.connections import Connection
from tespy.models import ModelTemplate
from tespy.networks import Network
from tespy.tools import UserDefinedEquation

CO2 = {"CO2": 1}
WATER = {"water": 1}


def economizer_pinch_func(ude):
    """Minimum temperature difference of the economizer without its hot end,
    where the steam evaporator already fixes the temperature difference."""
    exchanger = ude.comps[0]
    T_hot, T_cold = exchanger._get_T_at_steps(exchanger._assign_steps())
    return ude.params["pinch"] - min((T_hot - T_cold)[:-1])


def economizer_pinch_dependents(ude):
    return ude.comps[0].td_pinch_dependents()


class CO2HeatPump(ModelTemplate):
    """Version 1 with the process parameters of Table 1."""

    eta_compressor = 0.833
    eta_turbine = 0.825
    eta_pump = 0.88
    T_source_in = 33.0
    dT_source = 10.0
    p_source = 2.0
    T_sink_in = 15.0
    p_sink_in = 1.0
    p_steam = 6.0
    T_steam = 200.0
    pinch = 5.0
    # minimum vapour content behind the turbine, sets the high pressure
    x_turbine_out = 0.6
    eta_mechanical = 1.0
    # relative pressure loss of the working fluid per heat exchanger passage
    pressure_loss = 0.0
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
        self.sink_hx = SectionedHeatExchanger("heat sink")
        self.ihx = SectionedHeatExchanger("internal heat exchanger")
        self.turbine = Turbine("turbine")
        self.evaporator = HeatExchanger("evaporator")
        self.pump = Pump("feed water pump")
        self.closer = CycleCloser("cycle closer")
        self.sink_inlet = Source("sink in")
        self.sink_outlet = Sink("sink out")
        self.source_inlet = Source("source in")
        self.source_outlet = Sink("source out")

        # working fluid, state numbers of Fig. 2
        self.c1 = Connection(self.closer, "out1", self.compressor, "in1", label="1")
        self.c2 = Connection(self.compressor, "out1", self.sink_hx, "in1", label="2")
        self.c5 = Connection(self.sink_hx, "out1", self.ihx, "in1", label="5")
        self.c6 = Connection(self.ihx, "out1", self.turbine, "in1", label="6")
        self.c7 = Connection(self.turbine, "out1", self.evaporator, "in2", label="7")
        self.c8 = Connection(self.evaporator, "out2", self.ihx, "in2", label="8")
        self.c0 = Connection(self.ihx, "out2", self.closer, "in1", label="1 closing")
        self.nw.add_conns(self.c1, self.c2, self.c5, self.c6, self.c7, self.c8, self.c0)

        # heat sink: feed water, steam
        self.w1 = Connection(self.sink_inlet, "out1", self.pump, "in1", label="sink in")
        self.w2 = Connection(self.pump, "out1", self.sink_hx, "in2", label="feed water")
        self.w3 = Connection(self.sink_hx, "out2", self.sink_outlet, "in1", label="sink out")
        self.nw.add_conns(self.w1, self.w2, self.w3)

        # heat source
        self.s1 = Connection(self.source_inlet, "out1", self.evaporator, "in1", label="source in")
        self.s2 = Connection(self.evaporator, "out1", self.source_outlet, "in1", label="source out")
        self.nw.add_conns(self.s1, self.s2)

        self.set_specifications()

    def set_specifications(self):
        pr = 1 - self.pressure_loss

        # machines
        self.compressor.set_attr(eta_s=self.eta_compressor)
        self.turbine.set_attr(eta_s=self.eta_turbine)
        self.pump.set_attr(eta_s=self.eta_pump)

        # heat exchangers. The evaporator has the pinch at both ends:
        # evaporation 5 K below the heat source outlet, superheating up to 5 K
        # below its inlet
        self.sink_hx.set_attr(pr1=pr, dp2=0, td_pinch=self.pinch, num_sections=self.sections)
        self.ihx.set_attr(pr1=pr, pr2=pr, td_pinch=self.pinch, num_sections=self.sections)
        self.evaporator.set_attr(dp1=0, pr2=pr, ttd_l=self.pinch, ttd_u=self.pinch)

        # working fluid
        self.c1.set_attr(fluid=CO2)
        self.c7.set_attr(x=self.x_turbine_out)

        # heat sink and heat source
        self.w1.set_attr(fluid=WATER, p=self.p_sink_in, T=self.T_sink_in, m=1)
        self.w3.set_attr(p=self.p_steam, T=self.T_steam)
        self.s1.set_attr(fluid=WATER, p=self.p_source, T=self.T_source_in)
        self.s2.set_attr(T=self.T_source_in - self.dT_source)

    # -- results --------------------------------------------------------------

    def performance(self):
        """COP of Eq. (1) and high pressure."""
        P = (self.compressor.P.val + self.turbine.P.val + self.pump.P.val) / self.eta_mechanical
        return {"COP": abs(self.sink_hx.Q.val) / P, "p_high": self.c2.p.val}


class CO2HeatPumpBypass(CO2HeatPump):
    """Version 2 with a turbine and version 3 with a throttle
    (:code:`expander="throttle"`)."""

    expander = "turbine"
    # high pressure in bar, replaces the vapour content behind the turbine
    p_high = None
    # temperature difference between the working fluid and the boiling water
    # at the cold end of the steam evaporator
    approach_evaporator = 5.0

    def _create_network(self):
        self.nw = Network(iterinfo=False)
        self.nw.units.set_defaults(
            temperature="degC", pressure="bar", pressure_difference="bar", enthalpy="kJ/kg",
            power="kW", heat="kW",
        )

        # components
        self.compressor = Compressor("compressor")
        self.sink_hx = SectionedHeatExchanger("steam evaporator and superheater")
        self.economizer = SectionedHeatExchanger("economizer")
        self.splitter = Splitter("bypass splitter")
        self.merge = Merge("bypass merge")
        self.ihx = SectionedHeatExchanger("internal heat exchanger")
        if self.expander == "turbine":
            self.expansion = Turbine("turbine")
        else:
            self.expansion = Valve("throttle")
        self.evaporator = HeatExchanger("evaporator")
        self.pump = Pump("feed water pump")
        self.closer = CycleCloser("cycle closer")
        self.sink_inlet = Source("sink in")
        self.sink_outlet = Sink("sink out")
        self.source_inlet = Source("source in")
        self.source_outlet = Sink("source out")

        # working fluid, state numbers of Fig. 2
        self.c1 = Connection(self.closer, "out1", self.compressor, "in1", label="1")
        self.c2 = Connection(self.compressor, "out1", self.sink_hx, "in1", label="2")
        self.c4 = Connection(self.sink_hx, "out1", self.splitter, "in1", label="4")
        self.c4e = Connection(self.splitter, "out1", self.economizer, "in1", label="4 economizer")
        self.c5 = Connection(self.economizer, "out1", self.merge, "in1", label="5")
        self.c4b = Connection(self.splitter, "out2", self.ihx, "in1", label="4 bypass")
        self.c6b = Connection(self.ihx, "out1", self.merge, "in2", label="6 bypass")
        self.c6 = Connection(self.merge, "out1", self.expansion, "in1", label="6")
        self.c7 = Connection(self.expansion, "out1", self.evaporator, "in2", label="7")
        self.c8 = Connection(self.evaporator, "out2", self.ihx, "in2", label="8")
        self.c0 = Connection(self.ihx, "out2", self.closer, "in1", label="1 closing")
        self.nw.add_conns(
            self.c1, self.c2, self.c4, self.c4e, self.c5, self.c4b, self.c6b, self.c6, self.c7,
            self.c8, self.c0,
        )

        # heat sink: feed water, boiling water, steam
        self.w1 = Connection(self.sink_inlet, "out1", self.pump, "in1", label="sink in")
        self.w2 = Connection(self.pump, "out1", self.economizer, "in2", label="feed water")
        self.w2s = Connection(self.economizer, "out2", self.sink_hx, "in2", label="boiling water")
        self.w3 = Connection(self.sink_hx, "out2", self.sink_outlet, "in1", label="sink out")
        self.nw.add_conns(self.w1, self.w2, self.w2s, self.w3)

        # heat source
        self.s1 = Connection(self.source_inlet, "out1", self.evaporator, "in1", label="source in")
        self.s2 = Connection(self.evaporator, "out1", self.source_outlet, "in1", label="source out")
        self.nw.add_conns(self.s1, self.s2)

        self.set_specifications()

    def set_specifications(self):
        pr = 1 - self.pressure_loss

        # machines. The throttle of version 3 carries no specification.
        self.compressor.set_attr(eta_s=self.eta_compressor)
        if self.expander == "turbine":
            self.expansion.set_attr(eta_s=self.eta_turbine)
        self.pump.set_attr(eta_s=self.eta_pump)

        # heat sink. No pressure loss of the working fluid is specified at the
        # economizer: it is parallel to the internal heat exchanger and has its
        # pressure loss through splitter and merge.
        self.sink_hx.set_attr(pr1=pr, dp2=0, ttd_l=self.approach_evaporator, num_sections=self.sections)
        self.economizer.set_attr(dp2=0, num_sections=self.sections)
        # the hot end is fixed by the steam evaporator, the share of the
        # economizer follows from a second pinch (td_pinch would not fix it)
        self.economizer_pinch = UserDefinedEquation(
            "economizer pinch", economizer_pinch_func, economizer_pinch_dependents,
            comps=[self.economizer], params={"pinch": self.pinch}
        )
        self.nw.add_ude(self.economizer_pinch)
        self.w2s.set_attr(x=0)

        # internal heat exchanger and evaporator, the latter with the pinch at
        # both ends as in version 1
        self.ihx.set_attr(pr1=pr, pr2=pr, td_pinch=self.pinch, num_sections=self.sections)
        self.evaporator.set_attr(dp1=0, pr2=pr, ttd_l=self.pinch, ttd_u=self.pinch)

        # working fluid
        self.c1.set_attr(fluid=CO2)
        if self.p_high is None:
            self.c7.set_attr(x=self.x_turbine_out)
        else:
            self.c2.set_attr(p=self.p_high)

        # heat sink and heat source
        self.w1.set_attr(fluid=WATER, p=self.p_sink_in, T=self.T_sink_in, m=1)
        self.w3.set_attr(p=self.p_steam, T=self.T_steam)
        self.s1.set_attr(fluid=WATER, p=self.p_source, T=self.T_source_in)
        self.s2.set_attr(T=self.T_source_in - self.dT_source)

    def performance(self):
        """COP of Eq. (1) and high pressure."""
        P_expansion = self.expansion.P.val if self.expander == "turbine" else 0.0
        P = (self.compressor.P.val + P_expansion + self.pump.P.val) / self.eta_mechanical
        Q = abs(self.sink_hx.Q.val) + abs(self.economizer.Q.val)
        return {"COP": Q / P, "p_high": self.c2.p.val}

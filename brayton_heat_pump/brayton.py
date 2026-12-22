"""Reversed Brayton heat pumps with air after Kabat et al. (2025): the simple
recuperated cycle PA0-R and the cycle PA3-CCTT-R with intercooled
compression and reheated expansion.

Topology of Fig. 1 of the paper:

- PA0-R: compressor (1 - 2), high temperature heat exchanger to the heat
  sink (2 - 3), hot side of the internal heat exchanger (3 - 4), turbine
  (4 - 5), low temperature heat exchanger from the heat source (5 - 6), cold
  side of the internal heat exchanger (6 - 1).
- PA3-CCTT-R: two compressors with a heat sink heat exchanger behind each
  (the heat sink flow is split in two equal parts), two turbines with a heat
  source heat exchanger behind each (the heat source flows through both in
  series, first behind the first turbine).

Working fluid, heat sink and heat source are air.

Specifications of both cycles:

- isentropic efficiency of every compressor and turbine,
- effectiveness of every heat exchanger, no pressure losses,
- low pressure and mass flow of the working fluid at state 1,
- heat sink: inlet temperature and pressure, outlet temperature, heat flow,
- heat source: inlet temperature and pressure, outlet temperature.

PA3-CCTT-R in addition: half of the heat sink flow through each heat sink
heat exchanger, both with the heat sink outlet temperature and half of the
heat flow, and the temperature of the heat source between its two heat
exchangers.
"""
import pandas as pd

from tespy.components import Compressor
from tespy.components import CycleCloser
from tespy.components import HeatExchanger
from tespy.components import Merge
from tespy.components import Sink
from tespy.components import Source
from tespy.components import Splitter
from tespy.components import Turbine
from tespy.connections import Connection
from tespy.connections import Ref
from tespy.models import ModelTemplate
from tespy.networks import Network

AIR = {"air": 1}


class BraytonHeatPump(ModelTemplate):
    """Simple recuperated cycle PA0-R with the parameters of Table 2."""

    Q_sink = 150.0
    T_sink_in = 100.0
    T_sink_out = 250.0
    T_source_in = 60.0
    T_source_out = -30.0
    eta_compressor = 0.75
    eta_turbine = 0.85
    effectiveness = 0.9
    p_low = 1.0
    p_secondary = 1.0
    # result of the optimisation of the paper (Table A2)
    m_working_fluid = 0.728
    # mechanical per thermal power of the machines (Table 6)
    eta_mechanical = 0.99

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
        self.compressor = Compressor("C")
        self.turbine = Turbine("T")
        self.hthx = HeatExchanger("HTHX")
        self.lthx = HeatExchanger("LTHX")
        self.ihx = HeatExchanger("IHX")
        self.closer = CycleCloser("cycle closer")
        self.sink_inlet = Source("heat sink inlet")
        self.sink_outlet = Sink("heat sink outlet")
        self.source_inlet = Source("heat source inlet")
        self.source_outlet = Sink("heat source outlet")

        # working fluid, state numbers of Fig. 1
        self.c1 = Connection(self.closer, "out1", self.compressor, "in1", label="1")
        self.c2 = Connection(self.compressor, "out1", self.hthx, "in1", label="2")
        self.c3 = Connection(self.hthx, "out1", self.ihx, "in1", label="3")
        self.c4 = Connection(self.ihx, "out1", self.turbine, "in1", label="4")
        self.c5 = Connection(self.turbine, "out1", self.lthx, "in2", label="5")
        self.c6 = Connection(self.lthx, "out2", self.ihx, "in2", label="6")
        self.c0 = Connection(self.ihx, "out2", self.closer, "in1", label="1 closing")
        self.nw.add_conns(self.c1, self.c2, self.c3, self.c4, self.c5, self.c6, self.c0)

        # heat sink (I, II) and heat source (III, IV)
        self.sink_in = Connection(self.sink_inlet, "out1", self.hthx, "in2", label="I")
        self.sink_out = Connection(self.hthx, "out2", self.sink_outlet, "in1", label="II")
        self.source_in = Connection(self.source_inlet, "out1", self.lthx, "in1", label="III")
        self.source_out = Connection(self.lthx, "out1", self.source_outlet, "in1", label="IV")
        self.nw.add_conns(self.sink_in, self.sink_out, self.source_in, self.source_out)

        self.set_specifications()

    def set_specifications(self):
        # machines
        self.compressor.set_attr(eta_s=self.eta_compressor)
        self.turbine.set_attr(eta_s=self.eta_turbine)

        # heat exchangers: fixed effectiveness, no pressure losses
        self.hthx.set_attr(pr1=1, pr2=1, eff_max=self.effectiveness, Q=-self.Q_sink)
        self.lthx.set_attr(pr1=1, pr2=1, eff_max=self.effectiveness)
        self.ihx.set_attr(pr1=1, pr2=1, eff_max=self.effectiveness)

        # working fluid
        self.c1.set_attr(fluid=AIR, p=self.p_low, m=self.m_working_fluid)

        # heat sink and heat source
        self.sink_in.set_attr(fluid=AIR, p=self.p_secondary, T=self.T_sink_in)
        self.sink_out.set_attr(T=self.T_sink_out)
        self.source_in.set_attr(fluid=AIR, p=self.p_secondary, T=self.T_source_in)
        self.source_out.set_attr(T=self.T_source_out)

    # -- results --------------------------------------------------------------

    def state_table(self):
        """Temperature, pressure and mass flow of the states of Fig. 1."""
        return pd.DataFrame({
            c.label: {"T": c.T.val, "p": c.p.val, "m": c.m.val}
            for c in self.nw.conns["object"] if c is not self.c0
        }).T

    def performance(self):
        """Mechanical power of the machines, heat flows and logarithmic
        mean temperature differences of the heat exchangers (Tables 6,
        A3) and the COP of the paper: heating and cooling per power."""
        P_compressor = self.compressor.P.val / self.eta_mechanical
        P_turbine = self.turbine.P.val * self.eta_mechanical
        P = P_compressor + P_turbine
        Q_sink = abs(self.hthx.Q.val)
        Q_source = abs(self.lthx.Q.val)
        return {
            ("C", "P_mech"): P_compressor,
            ("T", "P_mech"): P_turbine,
            ("HTHX", "td_log"): abs(self.hthx.Q.val_SI) / self.hthx.UA.val_SI,
            ("LTHX", "Q"): Q_source,
            ("LTHX", "td_log"): abs(self.lthx.Q.val_SI) / self.lthx.UA.val_SI,
            ("IHX", "Q"): abs(self.ihx.Q.val),
            ("IHX", "td_log"): abs(self.ihx.Q.val_SI) / self.ihx.UA.val_SI,
            ("cycle", "COP_total"): (Q_sink + Q_source) / P,
        }


class BraytonHeatPumpIntercooledReheated(BraytonHeatPump):
    """Cycle PA3-CCTT-R with intercooled compression and reheated
    expansion."""

    # results of the optimisation of the paper (Table A2)
    m_working_fluid = 0.488
    T_source_intermediate = 37.0

    def _create_network(self):
        self.nw = Network(iterinfo=False)
        self.nw.units.set_defaults(
            temperature="degC", pressure="bar", pressure_difference="bar", enthalpy="kJ/kg",
            power="kW", heat="kW",
        )

        # components
        self.compressor_1 = Compressor("C1")
        self.compressor_2 = Compressor("C2")
        self.turbine_1 = Turbine("T1")
        self.turbine_2 = Turbine("T2")
        self.hthx_1 = HeatExchanger("HTHX1")
        self.hthx_2 = HeatExchanger("HTHX2")
        self.lthx_1 = HeatExchanger("LTHX1")
        self.lthx_2 = HeatExchanger("LTHX2")
        self.ihx = HeatExchanger("IHX")
        self.closer = CycleCloser("cycle closer")
        self.sink_inlet = Source("heat sink inlet")
        self.sink_outlet = Sink("heat sink outlet")
        self.sink_splitter = Splitter("heat sink splitter")
        self.sink_merge = Merge("heat sink merge")
        self.source_inlet = Source("heat source inlet")
        self.source_outlet = Sink("heat source outlet")

        # working fluid, state numbers of Fig. 1
        self.c1 = Connection(self.closer, "out1", self.compressor_1, "in1", label="1")
        self.c2 = Connection(self.compressor_1, "out1", self.hthx_1, "in1", label="2")
        self.c3 = Connection(self.hthx_1, "out1", self.compressor_2, "in1", label="3")
        self.c4 = Connection(self.compressor_2, "out1", self.hthx_2, "in1", label="4")
        self.c5 = Connection(self.hthx_2, "out1", self.ihx, "in1", label="5")
        self.c6 = Connection(self.ihx, "out1", self.turbine_1, "in1", label="6")
        self.c7 = Connection(self.turbine_1, "out1", self.lthx_1, "in2", label="7")
        self.c8 = Connection(self.lthx_1, "out2", self.turbine_2, "in1", label="8")
        self.c9 = Connection(self.turbine_2, "out1", self.lthx_2, "in2", label="9")
        self.c10 = Connection(self.lthx_2, "out2", self.ihx, "in2", label="10")
        self.c0 = Connection(self.ihx, "out2", self.closer, "in1", label="1 closing")
        self.nw.add_conns(
            self.c1, self.c2, self.c3, self.c4, self.c5, self.c6, self.c7, self.c8, self.c9,
            self.c10, self.c0,
        )

        # heat sink in two parallel parts: I' and II' at HTHX2, I'' and
        # II'' at HTHX1
        self.sink_in = Connection(self.sink_inlet, "out1", self.sink_splitter, "in1", label="I")
        self.sink_in_1 = Connection(self.sink_splitter, "out1", self.hthx_1, "in2", label="I''")
        self.sink_in_2 = Connection(self.sink_splitter, "out2", self.hthx_2, "in2", label="I'")
        self.sink_out_1 = Connection(self.hthx_1, "out2", self.sink_merge, "in1", label="II''")
        self.sink_out_2 = Connection(self.hthx_2, "out2", self.sink_merge, "in2", label="II'")
        self.sink_out = Connection(self.sink_merge, "out1", self.sink_outlet, "in1", label="II")
        self.nw.add_conns(
            self.sink_in, self.sink_in_1, self.sink_in_2, self.sink_out_1, self.sink_out_2,
            self.sink_out,
        )

        # heat source in series: III, V between the heat exchangers, IV
        self.source_in = Connection(self.source_inlet, "out1", self.lthx_1, "in1", label="III")
        self.source_mid = Connection(self.lthx_1, "out1", self.lthx_2, "in1", label="V")
        self.source_out = Connection(self.lthx_2, "out1", self.source_outlet, "in1", label="IV")
        self.nw.add_conns(self.source_in, self.source_mid, self.source_out)

        self.set_specifications()

    def set_specifications(self):
        # machines
        self.compressor_1.set_attr(eta_s=self.eta_compressor)
        self.compressor_2.set_attr(eta_s=self.eta_compressor)
        self.turbine_1.set_attr(eta_s=self.eta_turbine)
        self.turbine_2.set_attr(eta_s=self.eta_turbine)

        # heat exchangers: fixed effectiveness, no pressure losses. The
        # parallel heat sink paths share both pressures, so the heat sink
        # side of HTHX2 carries no pressure ratio. Half of the heat flow in
        # HTHX1, the other half follows from equal flows and temperatures.
        self.hthx_1.set_attr(pr1=1, pr2=1, eff_max=self.effectiveness, Q=-self.Q_sink / 2)
        self.hthx_2.set_attr(pr1=1, eff_max=self.effectiveness)
        self.lthx_1.set_attr(pr1=1, pr2=1, eff_max=self.effectiveness)
        self.lthx_2.set_attr(pr1=1, pr2=1, eff_max=self.effectiveness)
        self.ihx.set_attr(pr1=1, pr2=1, eff_max=self.effectiveness)

        # working fluid
        self.c1.set_attr(fluid=AIR, p=self.p_low, m=self.m_working_fluid)

        # heat sink: equal parts of the flow with equal outlet temperatures
        self.sink_in.set_attr(fluid=AIR, p=self.p_secondary, T=self.T_sink_in)
        self.sink_in_1.set_attr(m=Ref(self.sink_in, 0.5, 0))
        self.sink_out_1.set_attr(T=self.T_sink_out)
        self.sink_out_2.set_attr(T=self.T_sink_out)

        # heat source
        self.source_in.set_attr(fluid=AIR, p=self.p_secondary, T=self.T_source_in)
        self.source_mid.set_attr(T=self.T_source_intermediate)
        self.source_out.set_attr(T=self.T_source_out)

    def performance(self):
        """Mechanical power of the machines, heat flows and logarithmic
        mean temperature differences of the heat exchangers (Tables 6,
        A3) and the COP of the paper: heating and cooling per power."""
        P_compressor_1 = self.compressor_1.P.val / self.eta_mechanical
        P_compressor_2 = self.compressor_2.P.val / self.eta_mechanical
        P_turbine_1 = self.turbine_1.P.val * self.eta_mechanical
        P_turbine_2 = self.turbine_2.P.val * self.eta_mechanical
        P = P_compressor_1 + P_compressor_2 + P_turbine_1 + P_turbine_2
        Q_sink = abs(self.hthx_1.Q.val) + abs(self.hthx_2.Q.val)
        Q_source = abs(self.lthx_1.Q.val) + abs(self.lthx_2.Q.val)
        return {
            ("C1", "P_mech"): P_compressor_1,
            ("C2", "P_mech"): P_compressor_2,
            ("T1", "P_mech"): P_turbine_1,
            ("T2", "P_mech"): P_turbine_2,
            ("HTHX1", "td_log"): abs(self.hthx_1.Q.val_SI) / self.hthx_1.UA.val_SI,
            ("HTHX2", "td_log"): abs(self.hthx_2.Q.val_SI) / self.hthx_2.UA.val_SI,
            ("LTHX1", "Q"): abs(self.lthx_1.Q.val),
            ("LTHX1", "td_log"): abs(self.lthx_1.Q.val_SI) / self.lthx_1.UA.val_SI,
            ("LTHX2", "Q"): abs(self.lthx_2.Q.val),
            ("LTHX2", "td_log"): abs(self.lthx_2.Q.val_SI) / self.lthx_2.UA.val_SI,
            ("IHX", "Q"): abs(self.ihx.Q.val),
            ("IHX", "td_log"): abs(self.ihx.Q.val_SI) / self.ihx.UA.val_SI,
            ("cycle", "COP_total"): (Q_sink + Q_source) / P,
        }

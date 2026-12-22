"""Supercritical CO2 Brayton cycles after Dyreby (2014): simple
recuperated cycle and recompression cycle at their design point.

Both are sized like the design subroutine of the thesis: the conductance UA
of the recuperators is given, not a temperature difference, and the mass
flow follows from the net power. Heat addition and rejection are plain
heat exchangers without a second side.

Topology of Fig. 1.1 of the thesis:

- simple cycle: compressor, cold side of the recuperator, primary heat
  exchanger, turbine, hot side of the recuperator, precooler.
- recompression cycle: compressor, cold side of the low temperature
  recuperator, merge with the flow of the recompressor, cold side of the
  high temperature recuperator, primary heat exchanger, turbine, hot side
  of the high and then of the low temperature recuperator, splitter to the
  precooler in front of the compressor and to the recompressor.

The thesis does not number the states, the connections are named after the
component they enter or leave.

Specifications of both cycles:

- isentropic efficiency of compressor and turbine,
- pressure ratio of every side of the recuperators, of the primary heat
  exchanger and of the precooler,
- temperature and pressure at the compressor inlet, pressure at the
  compressor outlet, turbine inlet temperature,
- conductance UA of the recuperator (user defined equation),
- net power of turbine and compressors (user defined equation).

Recompression cycle in addition: isentropic efficiency of the recompressor,
conductance of the high temperature recuperator and the fraction of the
flow that goes to the recompressor.
"""
import math

import pandas as pd

from tespy.components import Compressor
from tespy.components import CycleCloser
from tespy.components import HeatExchanger
from tespy.components import Merge
from tespy.components import SimpleHeatExchanger
from tespy.components import Splitter
from tespy.components import Turbine
from tespy.connections import Connection
from tespy.connections import Ref
from tespy.models.template import ModelTemplate
from tespy.networks import Network
from tespy.tools import UserDefinedEquation
from tespy.tools.fluid_properties import T_mix_ph

from reference_recompression import COMMON
from reference_recompression import DESIGNS

# choice within the 10 to 20 of the thesis (Sect. 2.2)
SUB_HEAT_EXCHANGERS = 15


def lmtd(dt_a, dt_b, dt_min=0.05):
    """Logarithmic mean with a linear continuation below :code:`dt_min`."""
    a, b = max(dt_a, dt_min), max(dt_b, dt_min)
    if abs(a - b) < 1e-9:
        value, slope_a, slope_b = (a + b) / 2, 0.5, 0.5
    else:
        log = math.log(a / b)
        value = (a - b) / log
        slope_a = (log - (a - b) / a) / log ** 2
        slope_b = ((a - b) / b - log) / log ** 2
    return value + slope_a * (dt_a - a) + slope_b * (dt_b - b)


def inverse_lmtd(dt_a, dt_b, dt_min=0.05):
    """1 / LMTD of a section, continued linearly below :code:`dt_min`: a
    section with a temperature cross then asks for a large UA that still
    grows with the cross, so the solver is pushed out of it."""
    value = lmtd(dt_a, dt_b, dt_min)
    if value >= dt_min:
        return 1 / value
    return 1 / dt_min + (dt_min - value) / dt_min ** 2


def temperature_differences(hot_in, hot_out, cold_in, cold_out):
    """Temperature difference at the ends of all sub-heat exchangers of
    equal duty, from the cold to the hot end."""
    dT = []
    for k in range(SUB_HEAT_EXCHANGERS + 1):
        f = k / SUB_HEAT_EXCHANGERS
        T_hot = T_mix_ph(
            hot_out.p.val_SI + f * (hot_in.p.val_SI - hot_out.p.val_SI),
            hot_out.h.val_SI + f * (hot_in.h.val_SI - hot_out.h.val_SI),
            hot_in.fluid_data, hot_in.mixing_rule
        )
        T_cold = T_mix_ph(
            cold_in.p.val_SI + f * (cold_out.p.val_SI - cold_in.p.val_SI),
            cold_in.h.val_SI + f * (cold_out.h.val_SI - cold_in.h.val_SI),
            cold_in.fluid_data, cold_in.mixing_rule
        )
        dT.append(T_hot - T_cold)
    return dT


def conductance(hot_in, hot_out, cold_in, cold_out):
    """UA in W/K: sum over the sub-heat exchangers."""
    Q = hot_in.m.val_SI * (hot_in.h.val_SI - hot_out.h.val_SI) / SUB_HEAT_EXCHANGERS
    dT = temperature_differences(hot_in, hot_out, cold_in, cold_out)
    return sum(Q * inverse_lmtd(dT[k], dT[k + 1]) for k in range(SUB_HEAT_EXCHANGERS))


def conductance_func(ude):
    return conductance(*ude.conns) / ude.params["UA"] - 1


def conductance_dependents(ude):
    hot_in, hot_out, cold_in, cold_out = ude.conns
    dependents = [hot_in.m] + [v for c in ude.conns for v in (c.p, c.h)]
    if cold_in.m is not hot_in.m:
        dependents.append(cold_in.m)
    return dependents


def net_power_func(ude):
    """Power of the turbine less the compressors equals the target in W;
    the connections are inlet and outlet of the turbine, then of every
    compressor."""
    pairs = list(zip(ude.conns[::2], ude.conns[1::2]))
    power = sum(c_in.m.val_SI * (c_in.h.val_SI - c_out.h.val_SI) for c_in, c_out in pairs)
    return (power - ude.params["P"]) / 1e6


def net_power_dependents(ude):
    variables = [v for c in ude.conns for v in (c.m, c.h)]
    return list({id(v): v for v in variables}.values())


class SCO2Simple(ModelTemplate):
    """Simple recuperated cycle."""

    def _parameter_lookup(self):
        return {}

    def _create_network(self):
        self.nw = Network(iterinfo=False)
        self.nw.units.set_defaults(
            temperature="degC", pressure="bar", enthalpy="kJ/kg", power="MW", heat="MW"
        )

        # components
        self.cycle_closer = CycleCloser("cycle closer")
        self.compressor = Compressor("compressor")
        self.recuperator = HeatExchanger("recuperator")
        self.heater = SimpleHeatExchanger("primary heat exchanger")
        self.turbine = Turbine("turbine")
        self.precooler = SimpleHeatExchanger("precooler")

        # CO2
        self.compressor_in = Connection(self.cycle_closer, "out1", self.compressor, "in1", label="compressor_in")
        self.compressor_out = Connection(self.compressor, "out1", self.recuperator, "in2", label="compressor_out")
        self.heater_in = Connection(self.recuperator, "out2", self.heater, "in1", label="heater_in")
        self.turbine_in = Connection(self.heater, "out1", self.turbine, "in1", label="turbine_in")
        self.turbine_out = Connection(self.turbine, "out1", self.recuperator, "in1", label="turbine_out")
        self.precooler_in = Connection(self.recuperator, "out1", self.precooler, "in1", label="precooler_in")
        self.precooler_out = Connection(self.precooler, "out1", self.cycle_closer, "in1", label="precooler_out")
        self.nw.add_conns(
            self.compressor_in, self.compressor_out, self.heater_in, self.turbine_in, self.turbine_out,
            self.precooler_in, self.precooler_out,
        )

        self.set_specifications()

    def set_specifications(self):
        """Inputs that all designs share. Temperature and pressure at the
        compressor inlet and the conductance of a design follow in
        :py:meth:`set_design`."""
        # machines
        self.compressor.set_attr(eta_s=COMMON["eta_compressor"])
        self.turbine.set_attr(eta_s=COMMON["eta_turbine"])

        # heat exchangers
        self.recuperator.set_attr(pr1=COMMON["pr"], pr2=COMMON["pr"])
        self.heater.set_attr(pr=COMMON["pr"])
        self.precooler.set_attr(pr=COMMON["pr"])

        # CO2
        self.compressor_in.set_attr(fluid={"CO2": 1})
        self.compressor_out.set_attr(p=COMMON["p_max"])
        self.turbine_in.set_attr(T=COMMON["T_turbine_in"])

        # conductance of the recuperator, connections: hot in, hot out,
        # cold in, cold out; set_design fills in the value in W/K
        self.lt_conductance = UserDefinedEquation(
            "recuperator conductance", conductance_func, conductance_dependents,
            conns=[self.turbine_out, self.precooler_in, self.compressor_out, self.heater_in],
            params={"UA": None}
        )
        self.nw.add_ude(self.lt_conductance)

        # net power, connections: inlet and outlet of turbine and compressor
        self.net_power_target = UserDefinedEquation(
            "net power", net_power_func, net_power_dependents,
            conns=[self.turbine_in, self.turbine_out, self.compressor_in, self.compressor_out],
            params={"P": COMMON["P_net"] * 1e6}
        )
        self.nw.add_ude(self.net_power_target)

    def set_design(self, name):
        """Inputs of a design of Table 6.1. The recuperator of the simple
        cycle is listed as the low temperature one."""
        design = DESIGNS.loc[name]
        self.compressor_in.set_attr(T=design["T_compressor_in"], p=design["p_min"])
        self.lt_conductance.params["UA"] = design["UA_LT"] * 1e6

    # -- results --------------------------------------------------------------

    def net_power(self):
        """Power of the turbine less the compressor in MW."""
        P_turbine = self.turbine_in.m.val_SI * (self.turbine_in.h.val_SI - self.turbine_out.h.val_SI)
        P_compressor = self.compressor_in.m.val_SI * (self.compressor_in.h.val_SI - self.compressor_out.h.val_SI)
        return (P_turbine + P_compressor) / 1e6

    def thermal_efficiency(self):
        return self.net_power() / self.heater.Q.val * 100

    def results(self, name):
        """Results in the format of the reference (index table, design,
        item, quantity)."""
        dT_recuperator = temperature_differences(
            self.turbine_out, self.precooler_in, self.compressor_out, self.heater_in
        )
        rows = [
            ("dT_min_LT", min(dT_recuperator)),
            ("m_turbine", self.turbine_in.m.val_SI),
            ("eta_thermal", self.thermal_efficiency()),
        ]
        table = pd.DataFrame(rows, columns=["quantity", "value"])
        table["table"], table["design"], table["item"] = "design", name, "cycle"
        return table.set_index(["table", "design", "item", "quantity"])["value"]


class SCO2Recompression(SCO2Simple):
    """Recompression cycle: a fraction of the flow bypasses precooler and
    main compressor and is compressed by the recompressor to the outlet of
    the low temperature recuperator."""

    def _create_network(self):
        self.nw = Network(iterinfo=False)
        self.nw.units.set_defaults(
            temperature="degC", pressure="bar", enthalpy="kJ/kg", power="MW", heat="MW"
        )

        # components
        self.cycle_closer = CycleCloser("cycle closer")
        self.compressor = Compressor("compressor")
        self.recompressor = Compressor("recompressor")
        self.lt_recuperator = HeatExchanger("low temperature recuperator")
        self.ht_recuperator = HeatExchanger("high temperature recuperator")
        self.merge = Merge("recompression merge", num_in=2)
        self.splitter = Splitter("recompression splitter", num_out=2)
        self.heater = SimpleHeatExchanger("primary heat exchanger")
        self.turbine = Turbine("turbine")
        self.precooler = SimpleHeatExchanger("precooler")

        # CO2
        self.compressor_in = Connection(self.cycle_closer, "out1", self.compressor, "in1", label="compressor_in")
        self.compressor_out = Connection(self.compressor, "out1", self.lt_recuperator, "in2", label="compressor_out")
        self.lt_cold_out = Connection(self.lt_recuperator, "out2", self.merge, "in1", label="lt_cold_out")
        self.recompressor_out = Connection(self.recompressor, "out1", self.merge, "in2", label="recompressor_out")
        self.ht_cold_in = Connection(self.merge, "out1", self.ht_recuperator, "in2", label="ht_cold_in")
        self.heater_in = Connection(self.ht_recuperator, "out2", self.heater, "in1", label="heater_in")
        self.turbine_in = Connection(self.heater, "out1", self.turbine, "in1", label="turbine_in")
        self.turbine_out = Connection(self.turbine, "out1", self.ht_recuperator, "in1", label="turbine_out")
        self.ht_hot_out = Connection(self.ht_recuperator, "out1", self.lt_recuperator, "in1", label="ht_hot_out")
        self.lt_hot_out = Connection(self.lt_recuperator, "out1", self.splitter, "in1", label="lt_hot_out")
        self.precooler_in = Connection(self.splitter, "out1", self.precooler, "in1", label="precooler_in")
        self.precooler_out = Connection(self.precooler, "out1", self.cycle_closer, "in1", label="precooler_out")
        self.recompressor_in = Connection(self.splitter, "out2", self.recompressor, "in1", label="recompressor_in")
        self.nw.add_conns(
            self.compressor_in, self.compressor_out, self.lt_cold_out, self.recompressor_out,
            self.ht_cold_in, self.heater_in, self.turbine_in, self.turbine_out, self.ht_hot_out,
            self.lt_hot_out, self.precooler_in, self.precooler_out, self.recompressor_in,
        )

        self.set_specifications()

    def set_specifications(self):
        """Inputs that all designs share. Temperature and pressure at the
        compressor inlet, the conductances and the recompression fraction
        of a design follow in :py:meth:`set_design`."""
        # machines
        self.compressor.set_attr(eta_s=COMMON["eta_compressor"])
        self.recompressor.set_attr(eta_s=COMMON["eta_recompressor"])
        self.turbine.set_attr(eta_s=COMMON["eta_turbine"])

        # heat exchangers
        self.lt_recuperator.set_attr(pr1=COMMON["pr"], pr2=COMMON["pr"])
        self.ht_recuperator.set_attr(pr1=COMMON["pr"], pr2=COMMON["pr"])
        self.heater.set_attr(pr=COMMON["pr"])
        self.precooler.set_attr(pr=COMMON["pr"])

        # CO2
        self.compressor_in.set_attr(fluid={"CO2": 1})
        self.compressor_out.set_attr(p=COMMON["p_max"])
        self.turbine_in.set_attr(T=COMMON["T_turbine_in"])

        # conductance of the recuperators, connections: hot in, hot out,
        # cold in, cold out; set_design fills in the value in W/K
        self.lt_conductance = UserDefinedEquation(
            "low temperature recuperator conductance", conductance_func, conductance_dependents,
            conns=[self.ht_hot_out, self.lt_hot_out, self.compressor_out, self.lt_cold_out],
            params={"UA": None}
        )
        self.ht_conductance = UserDefinedEquation(
            "high temperature recuperator conductance", conductance_func, conductance_dependents,
            conns=[self.turbine_out, self.ht_hot_out, self.ht_cold_in, self.heater_in],
            params={"UA": None}
        )
        self.nw.add_ude(self.lt_conductance, self.ht_conductance)

        # net power, connections: inlet and outlet of turbine, compressor
        # and recompressor
        self.net_power_target = UserDefinedEquation(
            "net power", net_power_func, net_power_dependents,
            conns=[
                self.turbine_in, self.turbine_out, self.compressor_in, self.compressor_out,
                self.recompressor_in, self.recompressor_out,
            ],
            params={"P": COMMON["P_net"] * 1e6}
        )
        self.nw.add_ude(self.net_power_target)

    def set_design(self, name):
        """Inputs of a design of Tables 6.1 and 6.2."""
        design = DESIGNS.loc[name]
        self.compressor_in.set_attr(T=design["T_compressor_in"], p=design["p_min"])
        self.lt_conductance.params["UA"] = design["UA_LT"] * 1e6
        self.ht_conductance.params["UA"] = design["UA_HT"] * 1e6
        self.recompressor_in.set_attr(m=Ref(self.lt_hot_out, design["recompression_fraction"], 0))

    # -- results --------------------------------------------------------------

    def net_power(self):
        """Power of the turbine less the compressors in MW."""
        P_turbine = self.turbine_in.m.val_SI * (self.turbine_in.h.val_SI - self.turbine_out.h.val_SI)
        P_compressor = self.compressor_in.m.val_SI * (self.compressor_in.h.val_SI - self.compressor_out.h.val_SI)
        P_recompressor = self.recompressor_in.m.val_SI * (
            self.recompressor_in.h.val_SI - self.recompressor_out.h.val_SI
        )
        return (P_turbine + P_compressor + P_recompressor) / 1e6

    def results(self, name):
        """Results in the format of the reference (index table, design,
        item, quantity)."""
        dT_lt_recuperator = temperature_differences(
            self.ht_hot_out, self.lt_hot_out, self.compressor_out, self.lt_cold_out
        )
        dT_ht_recuperator = temperature_differences(
            self.turbine_out, self.ht_hot_out, self.ht_cold_in, self.heater_in
        )
        rows = [
            ("dT_min_LT", min(dT_lt_recuperator)),
            ("m_turbine", self.turbine_in.m.val_SI),
            ("eta_thermal", self.thermal_efficiency()),
            ("dT_min_HT", min(dT_ht_recuperator)),
        ]
        table = pd.DataFrame(rows, columns=["quantity", "value"])
        table["table"], table["design"], table["item"] = "design", name, "cycle"
        return table.set_index(["table", "design", "item", "quantity"])["value"]


def create(name):
    """Model of a design of the reference."""
    model = SCO2Simple() if name.startswith("simple") else SCO2Recompression()
    model.set_design(name)
    return model

"""Closed supercritical CO2 power cycles after Penkuhn and Tsatsaronis (2018):
the four configurations of Fig. 1 with 100 MW net power.

Topology of Fig. 1 of the paper, state numbers of Fig. 1 and Table 5:

- (a) recuperated cycle: compressor C-1 (1 - 2), cold side of the
  recuperator E-2 (2 - 3), primary heat exchanger E-1 (3 - 4), turbine T-1
  (4 - 5), hot side of E-2 (5 - 6), cooler E-3 (6 - 1).
- (b) reheating cycle: as (a), with the turbine split into T-1a (4 - 10)
  and T-1b (11 - 5) and the reheater E-1b (10 - 11) in between, the primary
  heat exchanger is E-1a (3 - 4).
- (c) recompression cycle: compressor C-1a (1 - 2), cold side of the low
  temperature recuperator E-2a (2 - 12), merge with the flow of the
  recompressor C-1b (11), cold side of the high temperature recuperator
  E-2b (13 - 3), E-1 (3 - 4), T-1 (4 - 5), hot side of E-2b (5 - 14) and
  E-2a (14 - 15), splitter to the cooler E-3 (6 - 1) and to C-1b (10 - 11).
- (d) modified recompression cycle: compressor C-1a (1 - 2), splitter to the
  intercooler E-3b (10 - 11) and to the recompressor C-1c (13 - 14), main
  compressor C-1b (11 - 12), cold side of E-2a (12 - 15), merge with the
  flow of C-1c (16), cold side of E-2b (16 - 3), E-1 (3 - 4), T-1 (4 - 5),
  hot side of E-2b (5 - 17) and E-2a (17 - 6), cooler E-3a (6 - 1).

Primary heat exchangers and coolers are simple heat exchangers without the
second side. The compressors are driven by motors and the turbines drive a
generator, all connected to one power bus that delivers the net power to
the grid.

Specifications of all cycles (Table 2):

- isentropic efficiency of compressors and turbines,
- efficiencies of motors (mechanical and motor efficiency of the
  compressors) and generators (mechanical efficiency of the turbine and
  generator efficiency),
- temperature and pressure at the inlet of the (first) compressor,
  temperature and pressure at the turbine inlet,
- pressure drops of primary heat exchangers, recuperators and coolers,
- minimum temperature difference of every recuperator, applied at its
  cold end like the terminal values of Table 5 show,
- net power.

Cycle specific inputs:

- (b) pressure at the outlet of T-1a and temperature at the outlet of the
  reheater (Table 5),
- (c) split of the recuperator pressure drops between E-2a and E-2b (Table
  5) and the recompressor outlet temperature equal to the temperature
  behind E-2a,
- (d) pressure at the outlet of C-1a and the split of the recuperator
  pressure drops (Table 5), temperature behind the intercooler E-3b equal
  to the compressor inlet temperature and the recompressor outlet
  temperature equal to the temperature behind E-2a.
"""
import pandas as pd

from tespy.components import Compressor
from tespy.components import CycleCloser
from tespy.components import Generator
from tespy.components import HeatExchanger
from tespy.components import Merge
from tespy.components import Motor
from tespy.components import PowerBus
from tespy.components import PowerSink
from tespy.components import SimpleHeatExchanger
from tespy.components import Splitter
from tespy.components import Turbine
from tespy.connections import Connection
from tespy.connections import PowerConnection
from tespy.connections import Ref
from tespy.models import ModelTemplate
from tespy.networks import Network

CO2 = {"CO2": 1}


class PenkuhnCycle(ModelTemplate):
    """Inputs of Table 2 shared by all configurations and results."""

    P_net = 100.0
    T_compressor_in = 35.0
    p_compressor_in = 75.0
    T_turbine_in = 600.0
    p_turbine_in = 250.0
    eta_s_turbine = 0.9
    eta_s_compressor = 0.85
    eta_motor = 0.98 * 0.97
    eta_generator = 0.99 * 0.99
    dp_heater = 7.0
    dp_recuperator_hot = 2.8
    dp_recuperator_cold = 1.4
    dp_cooler = 0.15
    td_recuperator = 5.0

    def _parameter_lookup(self):
        return {}

    def _new_network(self):
        self.nw = Network(iterinfo=False)
        self.nw.units.set_defaults(
            temperature="degC", pressure="bar", pressure_difference="bar", enthalpy="kJ/kg",
            power="MW", heat="MW",
        )

    # -- results --------------------------------------------------------------

    def state_table(self):
        """Temperature in degC and pressure in bar of the numbered states."""
        conns = self.nw.conns["object"]
        return pd.DataFrame({
            label: {"T": conn.T.val, "p": conn.p.val}
            for label, conn in conns.items() if label.isdigit()
        }).T

    def thermal_efficiency(self):
        """Net power per heat supplied in % (Eq. 1)."""
        return self.grid_connection.E.val / self.heat_supply() * 100


class SCO2Recuperated(PenkuhnCycle):
    """Recuperated cycle (a)."""

    def _create_network(self):
        self._new_network()

        # components
        self.compressor = Compressor("C-1")
        self.recuperator = HeatExchanger("E-2")
        self.heater = SimpleHeatExchanger("E-1")
        self.turbine = Turbine("T-1")
        self.cooler = SimpleHeatExchanger("E-3")
        self.closer = CycleCloser("cycle closer")

        # power system
        self.motor = Motor("motor C-1")
        self.generator = Generator("G-1")
        self.bus = PowerBus("distribution", num_in=1, num_out=2)
        self.grid = PowerSink("grid")

        # CO2, state numbers of Fig. 1 (a)
        self.c1 = Connection(self.closer, "out1", self.compressor, "in1", label="1")
        self.c2 = Connection(self.compressor, "out1", self.recuperator, "in2", label="2")
        self.c3 = Connection(self.recuperator, "out2", self.heater, "in1", label="3")
        self.c4 = Connection(self.heater, "out1", self.turbine, "in1", label="4")
        self.c5 = Connection(self.turbine, "out1", self.recuperator, "in1", label="5")
        self.c6 = Connection(self.recuperator, "out1", self.cooler, "in1", label="6")
        self.c0 = Connection(self.cooler, "out1", self.closer, "in1", label="1 closing")
        self.nw.add_conns(self.c1, self.c2, self.c3, self.c4, self.c5, self.c6, self.c0)

        # power
        self.e_turbine = PowerConnection(self.turbine, "power", self.generator, "power_in", label="e1")
        self.e_generator = PowerConnection(self.generator, "power_out", self.bus, "power_in1", label="e2")
        self.e_motor = PowerConnection(self.bus, "power_out1", self.motor, "power_in", label="e4")
        self.e_compressor = PowerConnection(self.motor, "power_out", self.compressor, "power", label="e5")
        self.grid_connection = PowerConnection(self.bus, "power_out2", self.grid, "power", label="e3")
        self.nw.add_conns(self.e_turbine, self.e_generator, self.e_motor, self.e_compressor, self.grid_connection)

        self.set_specifications()

    def set_specifications(self):
        # machines
        self.compressor.set_attr(eta_s=self.eta_s_compressor)
        self.turbine.set_attr(eta_s=self.eta_s_turbine)
        self.motor.set_attr(eta=self.eta_motor)
        self.generator.set_attr(eta=self.eta_generator)

        # heat exchangers
        self.recuperator.set_attr(dp1=self.dp_recuperator_hot, dp2=self.dp_recuperator_cold, ttd_l=self.td_recuperator)
        self.heater.set_attr(dp=self.dp_heater)
        self.cooler.set_attr(dp=self.dp_cooler)

        # CO2
        self.c1.set_attr(fluid=CO2, T=self.T_compressor_in, p=self.p_compressor_in)
        self.c4.set_attr(T=self.T_turbine_in, p=self.p_turbine_in)

        # power
        self.grid_connection.set_attr(E=self.P_net)

    def heat_supply(self):
        return self.heater.Q.val


class SCO2Reheating(PenkuhnCycle):
    """Reheating cycle (b)."""

    # Table 5 (b): outlet of T-1a
    p_reheat = 161.82

    def _create_network(self):
        self._new_network()

        # components
        self.compressor = Compressor("C-1")
        self.recuperator = HeatExchanger("E-2")
        self.heater = SimpleHeatExchanger("E-1a")
        self.turbine_hp = Turbine("T-1a")
        self.reheater = SimpleHeatExchanger("E-1b")
        self.turbine_lp = Turbine("T-1b")
        self.cooler = SimpleHeatExchanger("E-3")
        self.closer = CycleCloser("cycle closer")

        # power system
        self.motor = Motor("motor C-1")
        self.generator = Generator("G-1")
        self.shaft = PowerBus("turbine shaft", num_in=2, num_out=1)
        self.bus = PowerBus("distribution", num_in=1, num_out=2)
        self.grid = PowerSink("grid")

        # CO2, state numbers of Fig. 1 (b)
        self.c1 = Connection(self.closer, "out1", self.compressor, "in1", label="1")
        self.c2 = Connection(self.compressor, "out1", self.recuperator, "in2", label="2")
        self.c3 = Connection(self.recuperator, "out2", self.heater, "in1", label="3")
        self.c4 = Connection(self.heater, "out1", self.turbine_hp, "in1", label="4")
        self.c10 = Connection(self.turbine_hp, "out1", self.reheater, "in1", label="10")
        self.c11 = Connection(self.reheater, "out1", self.turbine_lp, "in1", label="11")
        self.c5 = Connection(self.turbine_lp, "out1", self.recuperator, "in1", label="5")
        self.c6 = Connection(self.recuperator, "out1", self.cooler, "in1", label="6")
        self.c0 = Connection(self.cooler, "out1", self.closer, "in1", label="1 closing")
        self.nw.add_conns(self.c1, self.c2, self.c3, self.c4, self.c10, self.c11, self.c5, self.c6, self.c0)

        # power
        self.e_turbine_hp = PowerConnection(self.turbine_hp, "power", self.shaft, "power_in1", label="e1a")
        self.e_turbine_lp = PowerConnection(self.turbine_lp, "power", self.shaft, "power_in2", label="e1b")
        self.e_shaft = PowerConnection(self.shaft, "power_out1", self.generator, "power_in", label="e1")
        self.e_generator = PowerConnection(self.generator, "power_out", self.bus, "power_in1", label="e2")
        self.e_motor = PowerConnection(self.bus, "power_out1", self.motor, "power_in", label="e4")
        self.e_compressor = PowerConnection(self.motor, "power_out", self.compressor, "power", label="e5")
        self.grid_connection = PowerConnection(self.bus, "power_out2", self.grid, "power", label="e3")
        self.nw.add_conns(
            self.e_turbine_hp, self.e_turbine_lp, self.e_shaft, self.e_generator, self.e_motor, self.e_compressor,
            self.grid_connection,
        )

        self.set_specifications()

    def set_specifications(self):
        # machines
        self.compressor.set_attr(eta_s=self.eta_s_compressor)
        self.turbine_hp.set_attr(eta_s=self.eta_s_turbine)
        self.turbine_lp.set_attr(eta_s=self.eta_s_turbine)
        self.motor.set_attr(eta=self.eta_motor)
        self.generator.set_attr(eta=self.eta_generator)

        # heat exchangers
        self.recuperator.set_attr(dp1=self.dp_recuperator_hot, dp2=self.dp_recuperator_cold, ttd_l=self.td_recuperator)
        self.heater.set_attr(dp=self.dp_heater)
        self.reheater.set_attr(dp=self.dp_heater)
        self.cooler.set_attr(dp=self.dp_cooler)

        # CO2
        self.c1.set_attr(fluid=CO2, T=self.T_compressor_in, p=self.p_compressor_in)
        self.c4.set_attr(T=self.T_turbine_in, p=self.p_turbine_in)
        self.c10.set_attr(p=self.p_reheat)
        self.c11.set_attr(T=self.T_turbine_in)

        # power
        self.grid_connection.set_attr(E=self.P_net)

    def heat_supply(self):
        return self.heater.Q.val + self.reheater.Q.val


class SCO2Recompression(PenkuhnCycle):
    """Recompression cycle (c)."""

    # Table 5 (c): split of the recuperator pressure drops
    dp_lt_hot = 1.79
    dp_ht_hot = 1.01
    dp_lt_cold = 0.89
    dp_ht_cold = 0.51

    def _create_network(self):
        self._new_network()

        # components
        self.compressor = Compressor("C-1a")
        self.recompressor = Compressor("C-1b")
        self.lt_recuperator = HeatExchanger("E-2a")
        self.ht_recuperator = HeatExchanger("E-2b")
        self.heater = SimpleHeatExchanger("E-1")
        self.turbine = Turbine("T-1")
        self.cooler = SimpleHeatExchanger("E-3")
        self.splitter = Splitter("splitter", num_out=2)
        self.merge = Merge("merge", num_in=2)
        self.closer = CycleCloser("cycle closer")

        # power system
        self.motor = Motor("motor C-1a")
        self.motor_recompressor = Motor("motor C-1b")
        self.generator = Generator("G-1")
        self.bus = PowerBus("distribution", num_in=1, num_out=3)
        self.grid = PowerSink("grid")

        # CO2, state numbers of Fig. 1 (c)
        self.c1 = Connection(self.closer, "out1", self.compressor, "in1", label="1")
        self.c2 = Connection(self.compressor, "out1", self.lt_recuperator, "in2", label="2")
        self.c12 = Connection(self.lt_recuperator, "out2", self.merge, "in1", label="12")
        self.c11 = Connection(self.recompressor, "out1", self.merge, "in2", label="11")
        self.c13 = Connection(self.merge, "out1", self.ht_recuperator, "in2", label="13")
        self.c3 = Connection(self.ht_recuperator, "out2", self.heater, "in1", label="3")
        self.c4 = Connection(self.heater, "out1", self.turbine, "in1", label="4")
        self.c5 = Connection(self.turbine, "out1", self.ht_recuperator, "in1", label="5")
        self.c14 = Connection(self.ht_recuperator, "out1", self.lt_recuperator, "in1", label="14")
        self.c15 = Connection(self.lt_recuperator, "out1", self.splitter, "in1", label="15")
        self.c6 = Connection(self.splitter, "out1", self.cooler, "in1", label="6")
        self.c10 = Connection(self.splitter, "out2", self.recompressor, "in1", label="10")
        self.c0 = Connection(self.cooler, "out1", self.closer, "in1", label="1 closing")
        self.nw.add_conns(
            self.c1, self.c2, self.c12, self.c11, self.c13, self.c3, self.c4, self.c5, self.c14, self.c15, self.c6,
            self.c10, self.c0,
        )

        # power
        self.e_turbine = PowerConnection(self.turbine, "power", self.generator, "power_in", label="e1")
        self.e_generator = PowerConnection(self.generator, "power_out", self.bus, "power_in1", label="e2")
        self.e_motor = PowerConnection(self.bus, "power_out1", self.motor, "power_in", label="e4")
        self.e_compressor = PowerConnection(self.motor, "power_out", self.compressor, "power", label="e5")
        self.e_motor_recompressor = PowerConnection(
            self.bus, "power_out2", self.motor_recompressor, "power_in", label="e6"
        )
        self.e_recompressor = PowerConnection(
            self.motor_recompressor, "power_out", self.recompressor, "power", label="e7"
        )
        self.grid_connection = PowerConnection(self.bus, "power_out3", self.grid, "power", label="e3")
        self.nw.add_conns(
            self.e_turbine, self.e_generator, self.e_motor, self.e_compressor, self.e_motor_recompressor,
            self.e_recompressor, self.grid_connection,
        )

        self.set_specifications()

    def set_specifications(self):
        # machines
        self.compressor.set_attr(eta_s=self.eta_s_compressor)
        self.recompressor.set_attr(eta_s=self.eta_s_compressor)
        self.turbine.set_attr(eta_s=self.eta_s_turbine)
        self.motor.set_attr(eta=self.eta_motor)
        self.motor_recompressor.set_attr(eta=self.eta_motor)
        self.generator.set_attr(eta=self.eta_generator)

        # heat exchangers
        self.lt_recuperator.set_attr(dp1=self.dp_lt_hot, dp2=self.dp_lt_cold, ttd_l=self.td_recuperator)
        self.ht_recuperator.set_attr(dp1=self.dp_ht_hot, dp2=self.dp_ht_cold, ttd_l=self.td_recuperator)
        self.heater.set_attr(dp=self.dp_heater)
        self.cooler.set_attr(dp=self.dp_cooler)

        # CO2
        self.c1.set_attr(fluid=CO2, T=self.T_compressor_in, p=self.p_compressor_in)
        self.c4.set_attr(T=self.T_turbine_in, p=self.p_turbine_in)
        # the split fraction follows from equal temperatures at the merge
        self.c11.set_attr(T=Ref(self.c12, 1, 0))

        # power
        self.grid_connection.set_attr(E=self.P_net)

    def heat_supply(self):
        return self.heater.Q.val


class SCO2ModifiedRecompression(PenkuhnCycle):
    """Modified recompression cycle (d)."""

    # Table 5 (d): outlet of C-1a and split of the recuperator pressure drops
    p_intermediate = 90.71
    dp_lt_hot = 1.40
    dp_ht_hot = 1.40
    dp_lt_cold = 0.70
    dp_ht_cold = 0.70

    def _create_network(self):
        self._new_network()

        # components
        self.precompressor = Compressor("C-1a")
        self.compressor = Compressor("C-1b")
        self.recompressor = Compressor("C-1c")
        self.lt_recuperator = HeatExchanger("E-2a")
        self.ht_recuperator = HeatExchanger("E-2b")
        self.heater = SimpleHeatExchanger("E-1")
        self.turbine = Turbine("T-1")
        self.cooler = SimpleHeatExchanger("E-3a")
        self.intercooler = SimpleHeatExchanger("E-3b")
        self.splitter = Splitter("splitter", num_out=2)
        self.merge = Merge("merge", num_in=2)
        self.closer = CycleCloser("cycle closer")

        # power system
        self.motor_precompressor = Motor("motor C-1a")
        self.motor = Motor("motor C-1b")
        self.motor_recompressor = Motor("motor C-1c")
        self.generator = Generator("G-1")
        self.bus = PowerBus("distribution", num_in=1, num_out=4)
        self.grid = PowerSink("grid")

        # CO2, state numbers of Fig. 1 (d)
        self.c1 = Connection(self.closer, "out1", self.precompressor, "in1", label="1")
        self.c2 = Connection(self.precompressor, "out1", self.splitter, "in1", label="2")
        self.c10 = Connection(self.splitter, "out1", self.intercooler, "in1", label="10")
        self.c11 = Connection(self.intercooler, "out1", self.compressor, "in1", label="11")
        self.c12 = Connection(self.compressor, "out1", self.lt_recuperator, "in2", label="12")
        self.c15 = Connection(self.lt_recuperator, "out2", self.merge, "in1", label="15")
        self.c13 = Connection(self.splitter, "out2", self.recompressor, "in1", label="13")
        self.c14 = Connection(self.recompressor, "out1", self.merge, "in2", label="14")
        self.c16 = Connection(self.merge, "out1", self.ht_recuperator, "in2", label="16")
        self.c3 = Connection(self.ht_recuperator, "out2", self.heater, "in1", label="3")
        self.c4 = Connection(self.heater, "out1", self.turbine, "in1", label="4")
        self.c5 = Connection(self.turbine, "out1", self.ht_recuperator, "in1", label="5")
        self.c17 = Connection(self.ht_recuperator, "out1", self.lt_recuperator, "in1", label="17")
        self.c6 = Connection(self.lt_recuperator, "out1", self.cooler, "in1", label="6")
        self.c0 = Connection(self.cooler, "out1", self.closer, "in1", label="1 closing")
        self.nw.add_conns(
            self.c1, self.c2, self.c10, self.c11, self.c12, self.c15, self.c13, self.c14, self.c16, self.c3, self.c4,
            self.c5, self.c17, self.c6, self.c0,
        )

        # power
        self.e_turbine = PowerConnection(self.turbine, "power", self.generator, "power_in", label="e1")
        self.e_generator = PowerConnection(self.generator, "power_out", self.bus, "power_in1", label="e2")
        self.e_motor_precompressor = PowerConnection(
            self.bus, "power_out1", self.motor_precompressor, "power_in", label="e4"
        )
        self.e_precompressor = PowerConnection(
            self.motor_precompressor, "power_out", self.precompressor, "power", label="e5"
        )
        self.e_motor = PowerConnection(self.bus, "power_out2", self.motor, "power_in", label="e6")
        self.e_compressor = PowerConnection(self.motor, "power_out", self.compressor, "power", label="e7")
        self.e_motor_recompressor = PowerConnection(
            self.bus, "power_out3", self.motor_recompressor, "power_in", label="e8"
        )
        self.e_recompressor = PowerConnection(
            self.motor_recompressor, "power_out", self.recompressor, "power", label="e9"
        )
        self.grid_connection = PowerConnection(self.bus, "power_out4", self.grid, "power", label="e3")
        self.nw.add_conns(
            self.e_turbine, self.e_generator, self.e_motor_precompressor, self.e_precompressor, self.e_motor,
            self.e_compressor, self.e_motor_recompressor, self.e_recompressor, self.grid_connection,
        )

        self.set_specifications()

    def set_specifications(self):
        # machines
        self.precompressor.set_attr(eta_s=self.eta_s_compressor)
        self.compressor.set_attr(eta_s=self.eta_s_compressor)
        self.recompressor.set_attr(eta_s=self.eta_s_compressor)
        self.turbine.set_attr(eta_s=self.eta_s_turbine)
        self.motor_precompressor.set_attr(eta=self.eta_motor)
        self.motor.set_attr(eta=self.eta_motor)
        self.motor_recompressor.set_attr(eta=self.eta_motor)
        self.generator.set_attr(eta=self.eta_generator)

        # heat exchangers
        self.lt_recuperator.set_attr(dp1=self.dp_lt_hot, dp2=self.dp_lt_cold, ttd_l=self.td_recuperator)
        self.ht_recuperator.set_attr(dp1=self.dp_ht_hot, dp2=self.dp_ht_cold, ttd_l=self.td_recuperator)
        self.heater.set_attr(dp=self.dp_heater)
        self.cooler.set_attr(dp=self.dp_cooler)
        self.intercooler.set_attr(dp=self.dp_cooler)

        # CO2
        self.c1.set_attr(fluid=CO2, T=self.T_compressor_in, p=self.p_compressor_in)
        self.c2.set_attr(p=self.p_intermediate)
        self.c11.set_attr(T=self.T_compressor_in)
        self.c4.set_attr(T=self.T_turbine_in, p=self.p_turbine_in)
        # the split fraction follows from equal temperatures at the merge
        self.c14.set_attr(T=Ref(self.c15, 1, 0))

        # power
        self.grid_connection.set_attr(E=self.P_net)

    def heat_supply(self):
        return self.heater.Q.val

"""HP-21: serial ammonia heat pumps of Jørgensen, Ommen, Elmegaard (2021).

One :code:`ModelTemplate` per plant of the paper (C 1A ... C 3B). A plant
has one, two or three units of the same type: type A is a one-stage cycle
(:py:class:`OneStageUnit`), type B a two-stage cycle with an open
intercooler and a low-stage desuperheater (:py:class:`TwoStageUnit`). The
refrigerant cycle of a unit is the same in all plants and is written once
in its unit class, the plants list their units and write out the
connections between them.

Topology (state names of Figs. A1 to A6, see the unit classes):

- Unit of type A: flooded evaporator (evap_in, evap_out), superheater
  (suction_sat - suction), compressor with heat loss (suction - dis_w -
  dis), high-stage desuperheater DSH,H (dis - cond_in), condenser COND
  (cond_in - cond_out), subcooler SC (cond_out - sc_out), expansion valve
  (valve_in - valve_out).
- Unit of type B: flooded evaporator, low-stage superheater and compressor
  (lp_suction_sat - lp_suction - lp_dis), low-stage desuperheater DSH,L
  (lp_dis - dshl_out), open intercooler (it_in: mixture of dshl_out and
  hpv_out, it_liq: liquid to the low pressure valve, hp_suction_sat: vapour
  to the high stage), high-stage superheater and compressor (hp_suction_sat
  - hp_suction - hp_dis), DSH,H, COND, SC, high pressure valve (hpv_in -
  hpv_out) and low pressure valve (it_liq - lpv_out).
- District heating water: strictly in series, unit 1 at the water inlet,
  within a unit (DSH,L -) SC - COND - DSH,H.
- Heat source: in series through the evaporators in the opposite
  direction, it enters the evaporator of the last unit.
- All compressor motors are fed from one power bus.

Specifications, from the paper (p. 302-304) and the authors' EES code
(motor efficiency 0.98, water and source pressure 5 bar, heat loss of the
compressors 10 % of the shaft work):

- evaporator: source outlet minus evaporation temperature (ttd_l) 2.5 K,
  vapour quality 0.7 at the outlet of the evaporator tubes,
- suction: 1 K superheat,
- compressors: isentropic efficiency 0.71 (one-stage), 0.79 (low stage)
  and 0.83 (high stage), heat loss 10 % of the shaft work, motor
  efficiency 0.98,
- intermediate pressure: geometric mean of evaporation and condensation
  pressure,
- condenser: saturated vapour at the inlet, saturated liquid at the
  outlet, saturation temperature minus water outlet (ttd_u) 2.5 K,
- subcooler and DSH,L: refrigerant outlet minus water inlet (ttd_l) 2.5 K,
- no pressure losses,
- water: 50 -> 80 degC, 5 bar, 1500 kW in total, equal load shares of the
  units (water enthalpy between the units),
- source: 10 -> 3 degC, 5 bar.

The pinch target variants of the plants (Table 5 of the paper) are in
:code:`targets.py`. They replace the water network
(:code:`_create_water`) and the specifications of the heat exchangers on
the water side (:code:`_specify_sink_side`) of a plant.
"""
from math import nan

import pandas as pd

from tespy.components import CycleCloser
from tespy.components import HeatExchanger
from tespy.components import PowerBus
from tespy.components import PowerSource
from tespy.components import SimpleHeatExchanger
from tespy.components import Sink
from tespy.components import Source
from tespy.components import Valve
from tespy.connections import Connection
from tespy.connections import PowerConnection
from tespy.tools import UserDefinedEquation

from blocks import CompressorWithHeatLoss
from blocks import FloodedEvaporator
from blocks import OpenIntercooler
from blocks import Unit
from blocks import geometric_mean_dependents
from blocks import geometric_mean_func
from fluids import NH3
from fluids import WATER
from plant import AmmoniaHeatPumpPlant

T_SINK = (50.0, 80.0)
T_SOURCE = (10.0, 3.0)
P_SOURCE = 5.0
PINCH = 2.5
X_EVAPORATOR = 0.7
SUPERHEAT = 1.0
F_LOSS = 0.1
ETA_MOTOR = 0.98
ETA_S_SINGLE = 0.71
ETA_S_LOW = 0.79
ETA_S_HIGH = 0.83


class OneStageUnit(Unit):
    """Refrigerant cycle of a unit of type A (Fig. A1).

    The plant connects the heat source to :code:`evaporator` (in2, out2),
    the district heating water to :code:`sc`, :code:`cond` and :code:`dshh`
    (in2, out2) and the power to :code:`compressor` (power_in1).
    """

    def __init__(self, nw, number, sink_heat_exchanger):
        hp = f"hp{number}"

        # components
        self.evaporator = FloodedEvaporator(f"{hp} evaporator")
        self.superheater = SimpleHeatExchanger(f"{hp} superheater")
        self.compressor = CompressorWithHeatLoss(f"{hp} compressor")
        self.dshh = sink_heat_exchanger(f"{hp} dshh")
        self.cond = sink_heat_exchanger(f"{hp} cond")
        self.sc = sink_heat_exchanger(f"{hp} sc")
        self.cycle_closer = CycleCloser(f"{hp} cycle closer")
        self.valve = Valve(f"{hp} valve")

        # refrigerant, state names of Fig. A1
        self.suction_sat = Connection(self.evaporator, "out1", self.superheater, "in1", label=f"{hp} suction_sat")
        self.suction = Connection(self.superheater, "out1", self.compressor, "in1", label=f"{hp} suction")
        self.dis = Connection(self.compressor, "out1", self.dshh, "in1", label=f"{hp} dis")
        self.cond_in = Connection(self.dshh, "out1", self.cond, "in1", label=f"{hp} cond_in")
        self.cond_out = Connection(self.cond, "out1", self.sc, "in1", label=f"{hp} cond_out")
        self.sc_out = Connection(self.sc, "out1", self.cycle_closer, "in1", label=f"{hp} sc_out")
        self.valve_in = Connection(self.cycle_closer, "out1", self.valve, "in1", label=f"{hp} valve_in")
        self.valve_out = Connection(self.valve, "out1", self.evaporator, "in1", label=f"{hp} valve_out")
        nw.add_conns(
            self.suction_sat, self.suction, self.dis, self.cond_in, self.cond_out, self.sc_out,
            self.valve_in, self.valve_out,
        )

        # blocks with their internal connections and equations
        nw.add_subsystems(self.evaporator, self.compressor)
        nw.add_ude(self.compressor.heat_loss_equation)

        # tables for the results and the pinch targets
        self.states = {
            "suction_sat": self.suction_sat,
            "suction": self.suction,
            "dis_w": self.compressor.discharge_adiabatic,
            "dis": self.dis,
            "cond_in": self.cond_in,
            "cond_out": self.cond_out,
            "sc_out": self.sc_out,
            "valve_in": self.valve_in,
            "valve_out": self.valve_out,
            "evap_in": self.evaporator.evaporator_in,
            "evap_out": self.evaporator.evaporator_out,
        }
        self.compressor_stages = {"single": self.compressor}
        self.sink_side = {"dshh": self.dshh, "cond": self.cond, "sc": self.sc}
        self.hot_streams = [
            (self.dshh, self.dis, self.cond_in),
            (self.cond, self.cond_in, self.cond_out),
            (self.sc, self.cond_out, self.sc_out),
        ]

    def set_specifications(self):
        # evaporator and suction
        self.evaporator.evaporator.set_attr(pr1=1, ttd_l=PINCH)
        self.evaporator.evaporator_out.set_attr(x=X_EVAPORATOR)
        self.superheater.set_attr(pr=1)
        self.suction.set_attr(td_dew=SUPERHEAT)

        # compressor
        self.compressor.compressor.set_attr(eta_s=ETA_S_SINGLE)
        self.compressor.heat_loss.set_attr(pr=1)
        self.compressor.heat_loss_equation.params["f_loss"] = F_LOSS
        self.compressor.motor.set_attr(eta=ETA_MOTOR)

        # condenser states
        self.cond_in.set_attr(x=1)
        self.cond_out.set_attr(x=0)
        self.sc_out.set_attr(fluid={NH3: 1})


class TwoStageUnit(Unit):
    """Refrigerant cycle of a unit of type B (Fig. A2): two stages with an
    open intercooler and a low-stage desuperheater.

    The plant connects the heat source to :code:`evaporator` (in2, out2),
    the district heating water to :code:`dshl`, :code:`sc`, :code:`cond`
    and :code:`dshh` (in2, out2) and the power to :code:`lp_compressor`
    and :code:`hp_compressor` (power_in1).
    """

    def __init__(self, nw, number, sink_heat_exchanger):
        hp = f"hp{number}"

        # components
        self.evaporator = FloodedEvaporator(f"{hp} evaporator")
        self.lp_superheater = SimpleHeatExchanger(f"{hp} lp superheater")
        self.lp_compressor = CompressorWithHeatLoss(f"{hp} lp compressor")
        self.dshl = sink_heat_exchanger(f"{hp} dshl")
        self.intercooler = OpenIntercooler(f"{hp} intercooler")
        self.lp_valve = Valve(f"{hp} lp valve")
        self.hp_superheater = SimpleHeatExchanger(f"{hp} hp superheater")
        self.hp_compressor = CompressorWithHeatLoss(f"{hp} hp compressor")
        self.dshh = sink_heat_exchanger(f"{hp} dshh")
        self.cond = sink_heat_exchanger(f"{hp} cond")
        self.sc = sink_heat_exchanger(f"{hp} sc")
        self.cycle_closer = CycleCloser(f"{hp} cycle closer")
        self.hp_valve = Valve(f"{hp} hp valve")

        # refrigerant, state names of Fig. A2: low stage, intercooler, high stage
        self.lp_suction_sat = Connection(
            self.evaporator, "out1", self.lp_superheater, "in1", label=f"{hp} lp_suction_sat"
        )
        self.lp_suction = Connection(self.lp_superheater, "out1", self.lp_compressor, "in1", label=f"{hp} lp_suction")
        self.lp_dis = Connection(self.lp_compressor, "out1", self.dshl, "in1", label=f"{hp} lp_dis")
        self.dshl_out = Connection(self.dshl, "out1", self.intercooler, "in1", label=f"{hp} dshl_out")
        self.it_liq = Connection(self.intercooler, "out1", self.lp_valve, "in1", label=f"{hp} it_liq")
        self.lpv_out = Connection(self.lp_valve, "out1", self.evaporator, "in1", label=f"{hp} lpv_out")
        self.hp_suction_sat = Connection(
            self.intercooler, "out2", self.hp_superheater, "in1", label=f"{hp} hp_suction_sat"
        )
        self.hp_suction = Connection(self.hp_superheater, "out1", self.hp_compressor, "in1", label=f"{hp} hp_suction")
        self.hp_dis = Connection(self.hp_compressor, "out1", self.dshh, "in1", label=f"{hp} hp_dis")
        self.cond_in = Connection(self.dshh, "out1", self.cond, "in1", label=f"{hp} cond_in")
        self.cond_out = Connection(self.cond, "out1", self.sc, "in1", label=f"{hp} cond_out")
        self.sc_out = Connection(self.sc, "out1", self.cycle_closer, "in1", label=f"{hp} sc_out")
        self.hpv_in = Connection(self.cycle_closer, "out1", self.hp_valve, "in1", label=f"{hp} hpv_in")
        self.hpv_out = Connection(self.hp_valve, "out1", self.intercooler, "in2", label=f"{hp} hpv_out")
        nw.add_conns(
            self.lp_suction_sat, self.lp_suction, self.lp_dis, self.dshl_out, self.it_liq, self.lpv_out,
            self.hp_suction_sat, self.hp_suction, self.hp_dis, self.cond_in, self.cond_out, self.sc_out,
            self.hpv_in, self.hpv_out,
        )

        # blocks with their internal connections and equations
        nw.add_subsystems(self.evaporator, self.lp_compressor, self.intercooler, self.hp_compressor)
        self.intermediate = self.intercooler.mixture
        self.intermediate_pressure = UserDefinedEquation(
            f"{hp} intermediate pressure", geometric_mean_func, geometric_mean_dependents,
            conns=[self.intermediate, self.evaporator.evaporator_in, self.cond_in],
            params={"p_fixed": None}, infer_composition=False
        )
        nw.add_ude(
            self.lp_compressor.heat_loss_equation, self.hp_compressor.heat_loss_equation, self.intermediate_pressure
        )

        # tables for the results and the pinch targets
        self.states = {
            "lp_suction_sat": self.lp_suction_sat,
            "lp_suction": self.lp_suction,
            "lp_dis_w": self.lp_compressor.discharge_adiabatic,
            "lp_dis": self.lp_dis,
            "dshl_out": self.dshl_out,
            "it_in": self.intercooler.mixture,
            "it_liq": self.it_liq,
            "lpv_out": self.lpv_out,
            "hp_suction_sat": self.hp_suction_sat,
            "hp_suction": self.hp_suction,
            "hp_dis_w": self.hp_compressor.discharge_adiabatic,
            "hp_dis": self.hp_dis,
            "cond_in": self.cond_in,
            "cond_out": self.cond_out,
            "sc_out": self.sc_out,
            "hpv_in": self.hpv_in,
            "hpv_out": self.hpv_out,
            "evap_in": self.evaporator.evaporator_in,
            "evap_out": self.evaporator.evaporator_out,
        }
        self.low_stage_desuperheater = (self.dshl, self.dshl_out)
        self.compressor_stages = {"low": self.lp_compressor, "high": self.hp_compressor}
        self.sink_side = {"dshl": self.dshl, "dshh": self.dshh, "cond": self.cond, "sc": self.sc}
        self.hot_streams = [
            (self.dshl, self.lp_dis, self.dshl_out),
            (self.dshh, self.hp_dis, self.cond_in),
            (self.cond, self.cond_in, self.cond_out),
            (self.sc, self.cond_out, self.sc_out),
        ]

    def set_specifications(self):
        # evaporator
        self.evaporator.evaporator.set_attr(pr1=1, ttd_l=PINCH)
        self.evaporator.evaporator_out.set_attr(x=X_EVAPORATOR)

        # low stage
        self.lp_superheater.set_attr(pr=1)
        self.lp_suction.set_attr(td_dew=SUPERHEAT)
        self.lp_compressor.compressor.set_attr(eta_s=ETA_S_LOW)
        self.lp_compressor.heat_loss.set_attr(pr=1)
        self.lp_compressor.heat_loss_equation.params["f_loss"] = F_LOSS
        self.lp_compressor.motor.set_attr(eta=ETA_MOTOR)

        # high stage
        self.hp_superheater.set_attr(pr=1)
        self.hp_suction.set_attr(td_dew=SUPERHEAT)
        self.hp_compressor.compressor.set_attr(eta_s=ETA_S_HIGH)
        self.hp_compressor.heat_loss.set_attr(pr=1)
        self.hp_compressor.heat_loss_equation.params["f_loss"] = F_LOSS
        self.hp_compressor.motor.set_attr(eta=ETA_MOTOR)

        # condenser states
        self.cond_in.set_attr(x=1)
        self.cond_out.set_attr(x=0)
        self.sc_out.set_attr(fluid={NH3: 1})


class HP21Plant(AmmoniaHeatPumpPlant):
    """Shared inputs and results of the HP-21 plants."""

    Q_SINK = 1500.0
    P_WATER = 5.0
    source_arrangement = "series"
    sink_heat_exchanger = HeatExchanger

    def _parameter_lookup(self):
        lookup = super()._parameter_lookup()
        lookup["load share"] = {"get": lambda: self.load_share, "set": self.set_load_shares}
        # the last unit takes the rest of the heat
        for unit in range(1, len(self.units)):
            lookup[f"load share {unit}"] = {
                "get": lambda unit=unit: self.load_share[unit - 1],
                "set": lambda value, unit=unit: self.set_load_share(unit, value),
            }
        return lookup

    def set_load_share(self, unit, value):
        shares = list(self.load_share[:-1])
        shares[unit - 1] = value
        self.set_load_shares(shares + [1 - sum(shares)])

    def kpis(self):
        rows = [(0, "plant", self.cop(), nan)]
        rows += [(unit, "intermediate", nan, c.p.val) for unit, c in self.intermediate.items()]
        return pd.DataFrame(rows, columns=["unit", "item", "COP", "p_int"]).set_index(["unit", "item"])

    def result_tables(self):
        return {
            "refrigerant": self.refrigerant_states(),
            "water": self.water_temperatures(),
            "source": self.source_temperatures(),
            "kpi": self.kpis(),
        }


class HP21C1A(HP21Plant):
    """C 1A: one one-stage unit."""

    units = ("A",)
    load_share = (1.0,)

    def _create_network(self):
        self.nw = self._network()

        # units
        self.hp1 = OneStageUnit(self.nw, 1, self.sink_heat_exchanger)
        self.unit_blocks = {1: self.hp1}

        # heat source
        self.source = Source("source inlet")
        self.source_sink = Sink("source outlet")
        self.src_in = Connection(self.source, "out1", self.hp1.evaporator, "in2", label="src_in")
        self.src_out_1 = Connection(self.hp1.evaporator, "out2", self.source_sink, "in1", label="src_hp1_out")
        self.nw.add_conns(self.src_in, self.src_out_1)
        self.src_out = self.src_out_1
        self.source_out = {1: self.src_out_1}

        self._create_water()

        # power
        self.grid = PowerSource("grid")
        self.bus = PowerBus("power distribution", num_in=1, num_out=1)
        self.e_grid = PowerConnection(self.grid, "power", self.bus, "power_in1", label="e_grid")
        self.e_compressor_1 = PowerConnection(
            self.bus, "power_out1", self.hp1.compressor, "power_in1", label="e_hp1 compressor"
        )
        self.nw.add_conns(self.e_grid, self.e_compressor_1)

        self.set_specifications()

    def _create_water(self):
        """District heating water in series: SC - COND - DSH,H."""
        self.water_source = Source("sink inlet")
        self.water_sink = Sink("sink outlet")

        # district heating water
        self.w_in = Connection(self.water_source, "out1", self.hp1.sc, "in2", label="w_in")
        self.w_sc_1 = Connection(self.hp1.sc, "out2", self.hp1.cond, "in2", label="w_hp1_sc")
        self.w_cond_1 = Connection(self.hp1.cond, "out2", self.hp1.dshh, "in2", label="w_hp1_cond")
        self.w_out = Connection(self.hp1.dshh, "out2", self.water_sink, "in1", label="w_hp1_dshh")
        self.nw.add_conns(self.w_in, self.w_sc_1, self.w_cond_1, self.w_out)

        # water states for the results
        self.water = {
            (1, "sc"): self.w_sc_1,
            (1, "cond"): self.w_cond_1,
            (1, "dshh"): self.w_out,
        }
        self.unit_boundaries = {}

    def set_specifications(self):
        # refrigerant cycles
        self.hp1.set_specifications()

        self._specify_sink_side()

        # heat source and district heating water temperatures
        self.src_in.set_attr(p=P_SOURCE, fluid={WATER: 1})
        self.set_source_temperatures(T_SOURCE)
        self.set_sink_temperatures(T_SINK)

    def _specify_sink_side(self):
        # heat exchangers to the district heating water
        self.hp1.dshh.set_attr(pr1=1, pr2=1)
        self.hp1.cond.set_attr(pr1=1, pr2=1, ttd_u=PINCH)
        self.hp1.sc.set_attr(pr1=1, pr2=1, ttd_l=PINCH)

        # district heating water
        self.w_in.set_attr(p=self.P_WATER, fluid={WATER: 1})


class HP21C1B(HP21Plant):
    """C 1B: one two-stage unit with open intercooler and DSH,L."""

    units = ("B",)
    load_share = (1.0,)

    def _create_network(self):
        self.nw = self._network()

        # units
        self.hp1 = TwoStageUnit(self.nw, 1, self.sink_heat_exchanger)
        self.unit_blocks = {1: self.hp1}

        # heat source
        self.source = Source("source inlet")
        self.source_sink = Sink("source outlet")
        self.src_in = Connection(self.source, "out1", self.hp1.evaporator, "in2", label="src_in")
        self.src_out_1 = Connection(self.hp1.evaporator, "out2", self.source_sink, "in1", label="src_hp1_out")
        self.nw.add_conns(self.src_in, self.src_out_1)
        self.src_out = self.src_out_1
        self.source_out = {1: self.src_out_1}

        self._create_water()

        # power
        self.grid = PowerSource("grid")
        self.bus = PowerBus("power distribution", num_in=1, num_out=2)
        self.e_grid = PowerConnection(self.grid, "power", self.bus, "power_in1", label="e_grid")
        self.e_lp_compressor_1 = PowerConnection(
            self.bus, "power_out1", self.hp1.lp_compressor, "power_in1", label="e_hp1 lp compressor"
        )
        self.e_hp_compressor_1 = PowerConnection(
            self.bus, "power_out2", self.hp1.hp_compressor, "power_in1", label="e_hp1 hp compressor"
        )
        self.nw.add_conns(self.e_grid, self.e_lp_compressor_1, self.e_hp_compressor_1)

        self.set_specifications()

    def _create_water(self):
        """District heating water in series: DSH,L - SC - COND - DSH,H."""
        self.water_source = Source("sink inlet")
        self.water_sink = Sink("sink outlet")

        # district heating water
        self.w_in = Connection(self.water_source, "out1", self.hp1.dshl, "in2", label="w_in")
        self.w_dshl_1 = Connection(self.hp1.dshl, "out2", self.hp1.sc, "in2", label="w_hp1_dshl")
        self.w_sc_1 = Connection(self.hp1.sc, "out2", self.hp1.cond, "in2", label="w_hp1_sc")
        self.w_cond_1 = Connection(self.hp1.cond, "out2", self.hp1.dshh, "in2", label="w_hp1_cond")
        self.w_out = Connection(self.hp1.dshh, "out2", self.water_sink, "in1", label="w_hp1_dshh")
        self.nw.add_conns(self.w_in, self.w_dshl_1, self.w_sc_1, self.w_cond_1, self.w_out)

        # water states for the results
        self.water = {
            (1, "dshl"): self.w_dshl_1,
            (1, "sc"): self.w_sc_1,
            (1, "cond"): self.w_cond_1,
            (1, "dshh"): self.w_out,
        }
        self.unit_boundaries = {}

    def set_specifications(self):
        # refrigerant cycles
        self.hp1.set_specifications()

        self._specify_sink_side()

        # heat source and district heating water temperatures
        self.src_in.set_attr(p=P_SOURCE, fluid={WATER: 1})
        self.set_source_temperatures(T_SOURCE)
        self.set_sink_temperatures(T_SINK)

    def _specify_sink_side(self):
        # heat exchangers to the district heating water
        self.hp1.dshl.set_attr(pr1=1, pr2=1, ttd_l=PINCH)
        self.hp1.dshh.set_attr(pr1=1, pr2=1)
        self.hp1.cond.set_attr(pr1=1, pr2=1, ttd_u=PINCH)
        self.hp1.sc.set_attr(pr1=1, pr2=1, ttd_l=PINCH)

        # district heating water
        self.w_in.set_attr(p=self.P_WATER, fluid={WATER: 1})


class HP21C2A(HP21Plant):
    """C 2A: two one-stage units."""

    units = ("A", "A")
    load_share = (1 / 2, 1 / 2)

    def _create_network(self):
        self.nw = self._network()

        # units
        self.hp1 = OneStageUnit(self.nw, 1, self.sink_heat_exchanger)
        self.hp2 = OneStageUnit(self.nw, 2, self.sink_heat_exchanger)
        self.unit_blocks = {1: self.hp1, 2: self.hp2}

        # heat source in series: unit 2, unit 1
        self.source = Source("source inlet")
        self.source_sink = Sink("source outlet")
        self.src_in = Connection(self.source, "out1", self.hp2.evaporator, "in2", label="src_in")
        self.src_out_2 = Connection(self.hp2.evaporator, "out2", self.hp1.evaporator, "in2", label="src_hp2_out")
        self.src_out_1 = Connection(self.hp1.evaporator, "out2", self.source_sink, "in1", label="src_hp1_out")
        self.nw.add_conns(self.src_in, self.src_out_2, self.src_out_1)
        self.src_out = self.src_out_1
        self.source_out = {2: self.src_out_2, 1: self.src_out_1}

        self._create_water()

        # power
        self.grid = PowerSource("grid")
        self.bus = PowerBus("power distribution", num_in=1, num_out=2)
        self.e_grid = PowerConnection(self.grid, "power", self.bus, "power_in1", label="e_grid")
        self.e_compressor_1 = PowerConnection(
            self.bus, "power_out1", self.hp1.compressor, "power_in1", label="e_hp1 compressor"
        )
        self.e_compressor_2 = PowerConnection(
            self.bus, "power_out2", self.hp2.compressor, "power_in1", label="e_hp2 compressor"
        )
        self.nw.add_conns(self.e_grid, self.e_compressor_1, self.e_compressor_2)

        self.set_specifications()

    def _create_water(self):
        """District heating water in series: per unit SC - COND - DSH,H."""
        self.water_source = Source("sink inlet")
        self.water_sink = Sink("sink outlet")

        # district heating water: unit 1, unit 2
        self.w_in = Connection(self.water_source, "out1", self.hp1.sc, "in2", label="w_in")
        self.w_sc_1 = Connection(self.hp1.sc, "out2", self.hp1.cond, "in2", label="w_hp1_sc")
        self.w_cond_1 = Connection(self.hp1.cond, "out2", self.hp1.dshh, "in2", label="w_hp1_cond")
        self.w_dshh_1 = Connection(self.hp1.dshh, "out2", self.hp2.sc, "in2", label="w_hp1_dshh")
        self.w_sc_2 = Connection(self.hp2.sc, "out2", self.hp2.cond, "in2", label="w_hp2_sc")
        self.w_cond_2 = Connection(self.hp2.cond, "out2", self.hp2.dshh, "in2", label="w_hp2_cond")
        self.w_out = Connection(self.hp2.dshh, "out2", self.water_sink, "in1", label="w_hp2_dshh")
        self.nw.add_conns(
            self.w_in, self.w_sc_1, self.w_cond_1, self.w_dshh_1, self.w_sc_2, self.w_cond_2, self.w_out,
        )

        # water states for the results and the load shares
        self.water = {
            (1, "sc"): self.w_sc_1,
            (1, "cond"): self.w_cond_1,
            (1, "dshh"): self.w_dshh_1,
            (2, "sc"): self.w_sc_2,
            (2, "cond"): self.w_cond_2,
            (2, "dshh"): self.w_out,
        }
        self.unit_boundaries = {1: self.w_dshh_1}

    def set_specifications(self):
        # refrigerant cycles
        self.hp1.set_specifications()
        self.hp2.set_specifications()

        self._specify_sink_side()

        # heat source and district heating water temperatures
        self.src_in.set_attr(p=P_SOURCE, fluid={WATER: 1})
        self.set_source_temperatures(T_SOURCE)
        self.set_sink_temperatures(T_SINK)

    def _specify_sink_side(self):
        # heat exchangers to the district heating water
        self.hp1.dshh.set_attr(pr1=1, pr2=1)
        self.hp1.cond.set_attr(pr1=1, pr2=1, ttd_u=PINCH)
        self.hp1.sc.set_attr(pr1=1, pr2=1, ttd_l=PINCH)
        self.hp2.dshh.set_attr(pr1=1, pr2=1)
        self.hp2.cond.set_attr(pr1=1, pr2=1, ttd_u=PINCH)
        self.hp2.sc.set_attr(pr1=1, pr2=1, ttd_l=PINCH)

        # district heating water
        self.w_in.set_attr(p=self.P_WATER, fluid={WATER: 1})


class HP21C2B(HP21Plant):
    """C 2B: two two-stage units."""

    units = ("B", "B")
    load_share = (1 / 2, 1 / 2)

    def _create_network(self):
        self.nw = self._network()

        # units
        self.hp1 = TwoStageUnit(self.nw, 1, self.sink_heat_exchanger)
        self.hp2 = TwoStageUnit(self.nw, 2, self.sink_heat_exchanger)
        self.unit_blocks = {1: self.hp1, 2: self.hp2}

        # heat source in series: unit 2, unit 1
        self.source = Source("source inlet")
        self.source_sink = Sink("source outlet")
        self.src_in = Connection(self.source, "out1", self.hp2.evaporator, "in2", label="src_in")
        self.src_out_2 = Connection(self.hp2.evaporator, "out2", self.hp1.evaporator, "in2", label="src_hp2_out")
        self.src_out_1 = Connection(self.hp1.evaporator, "out2", self.source_sink, "in1", label="src_hp1_out")
        self.nw.add_conns(self.src_in, self.src_out_2, self.src_out_1)
        self.src_out = self.src_out_1
        self.source_out = {2: self.src_out_2, 1: self.src_out_1}

        self._create_water()

        # power
        self.grid = PowerSource("grid")
        self.bus = PowerBus("power distribution", num_in=1, num_out=4)
        self.e_grid = PowerConnection(self.grid, "power", self.bus, "power_in1", label="e_grid")
        self.e_lp_compressor_1 = PowerConnection(
            self.bus, "power_out1", self.hp1.lp_compressor, "power_in1", label="e_hp1 lp compressor"
        )
        self.e_hp_compressor_1 = PowerConnection(
            self.bus, "power_out2", self.hp1.hp_compressor, "power_in1", label="e_hp1 hp compressor"
        )
        self.e_lp_compressor_2 = PowerConnection(
            self.bus, "power_out3", self.hp2.lp_compressor, "power_in1", label="e_hp2 lp compressor"
        )
        self.e_hp_compressor_2 = PowerConnection(
            self.bus, "power_out4", self.hp2.hp_compressor, "power_in1", label="e_hp2 hp compressor"
        )
        self.nw.add_conns(
            self.e_grid, self.e_lp_compressor_1, self.e_hp_compressor_1, self.e_lp_compressor_2,
            self.e_hp_compressor_2,
        )

        self.set_specifications()

    def _create_water(self):
        """District heating water in series: per unit DSH,L - SC - COND - DSH,H."""
        self.water_source = Source("sink inlet")
        self.water_sink = Sink("sink outlet")

        # district heating water: unit 1, unit 2
        self.w_in = Connection(self.water_source, "out1", self.hp1.dshl, "in2", label="w_in")
        self.w_dshl_1 = Connection(self.hp1.dshl, "out2", self.hp1.sc, "in2", label="w_hp1_dshl")
        self.w_sc_1 = Connection(self.hp1.sc, "out2", self.hp1.cond, "in2", label="w_hp1_sc")
        self.w_cond_1 = Connection(self.hp1.cond, "out2", self.hp1.dshh, "in2", label="w_hp1_cond")
        self.w_dshh_1 = Connection(self.hp1.dshh, "out2", self.hp2.dshl, "in2", label="w_hp1_dshh")
        self.w_dshl_2 = Connection(self.hp2.dshl, "out2", self.hp2.sc, "in2", label="w_hp2_dshl")
        self.w_sc_2 = Connection(self.hp2.sc, "out2", self.hp2.cond, "in2", label="w_hp2_sc")
        self.w_cond_2 = Connection(self.hp2.cond, "out2", self.hp2.dshh, "in2", label="w_hp2_cond")
        self.w_out = Connection(self.hp2.dshh, "out2", self.water_sink, "in1", label="w_hp2_dshh")
        self.nw.add_conns(
            self.w_in, self.w_dshl_1, self.w_sc_1, self.w_cond_1, self.w_dshh_1, self.w_dshl_2, self.w_sc_2,
            self.w_cond_2, self.w_out,
        )

        # water states for the results and the load shares
        self.water = {
            (1, "dshl"): self.w_dshl_1,
            (1, "sc"): self.w_sc_1,
            (1, "cond"): self.w_cond_1,
            (1, "dshh"): self.w_dshh_1,
            (2, "dshl"): self.w_dshl_2,
            (2, "sc"): self.w_sc_2,
            (2, "cond"): self.w_cond_2,
            (2, "dshh"): self.w_out,
        }
        self.unit_boundaries = {1: self.w_dshh_1}

    def set_specifications(self):
        # refrigerant cycles
        self.hp1.set_specifications()
        self.hp2.set_specifications()

        self._specify_sink_side()

        # heat source and district heating water temperatures
        self.src_in.set_attr(p=P_SOURCE, fluid={WATER: 1})
        self.set_source_temperatures(T_SOURCE)
        self.set_sink_temperatures(T_SINK)

    def _specify_sink_side(self):
        # heat exchangers to the district heating water
        self.hp1.dshl.set_attr(pr1=1, pr2=1, ttd_l=PINCH)
        self.hp1.dshh.set_attr(pr1=1, pr2=1)
        self.hp1.cond.set_attr(pr1=1, pr2=1, ttd_u=PINCH)
        self.hp1.sc.set_attr(pr1=1, pr2=1, ttd_l=PINCH)
        self.hp2.dshl.set_attr(pr1=1, pr2=1, ttd_l=PINCH)
        self.hp2.dshh.set_attr(pr1=1, pr2=1)
        self.hp2.cond.set_attr(pr1=1, pr2=1, ttd_u=PINCH)
        self.hp2.sc.set_attr(pr1=1, pr2=1, ttd_l=PINCH)

        # district heating water
        self.w_in.set_attr(p=self.P_WATER, fluid={WATER: 1})


class HP21C3A(HP21Plant):
    """C 3A: three one-stage units."""

    units = ("A", "A", "A")
    load_share = (1 / 3, 1 / 3, 1 / 3)

    def _create_network(self):
        self.nw = self._network()

        # units
        self.hp1 = OneStageUnit(self.nw, 1, self.sink_heat_exchanger)
        self.hp2 = OneStageUnit(self.nw, 2, self.sink_heat_exchanger)
        self.hp3 = OneStageUnit(self.nw, 3, self.sink_heat_exchanger)
        self.unit_blocks = {1: self.hp1, 2: self.hp2, 3: self.hp3}

        # heat source in series: unit 3, unit 2, unit 1
        self.source = Source("source inlet")
        self.source_sink = Sink("source outlet")
        self.src_in = Connection(self.source, "out1", self.hp3.evaporator, "in2", label="src_in")
        self.src_out_3 = Connection(self.hp3.evaporator, "out2", self.hp2.evaporator, "in2", label="src_hp3_out")
        self.src_out_2 = Connection(self.hp2.evaporator, "out2", self.hp1.evaporator, "in2", label="src_hp2_out")
        self.src_out_1 = Connection(self.hp1.evaporator, "out2", self.source_sink, "in1", label="src_hp1_out")
        self.nw.add_conns(self.src_in, self.src_out_3, self.src_out_2, self.src_out_1)
        self.src_out = self.src_out_1
        self.source_out = {3: self.src_out_3, 2: self.src_out_2, 1: self.src_out_1}

        self._create_water()

        # power
        self.grid = PowerSource("grid")
        self.bus = PowerBus("power distribution", num_in=1, num_out=3)
        self.e_grid = PowerConnection(self.grid, "power", self.bus, "power_in1", label="e_grid")
        self.e_compressor_1 = PowerConnection(
            self.bus, "power_out1", self.hp1.compressor, "power_in1", label="e_hp1 compressor"
        )
        self.e_compressor_2 = PowerConnection(
            self.bus, "power_out2", self.hp2.compressor, "power_in1", label="e_hp2 compressor"
        )
        self.e_compressor_3 = PowerConnection(
            self.bus, "power_out3", self.hp3.compressor, "power_in1", label="e_hp3 compressor"
        )
        self.nw.add_conns(self.e_grid, self.e_compressor_1, self.e_compressor_2, self.e_compressor_3)

        self.set_specifications()

    def _create_water(self):
        """District heating water in series: per unit SC - COND - DSH,H."""
        self.water_source = Source("sink inlet")
        self.water_sink = Sink("sink outlet")

        # district heating water: unit 1, unit 2, unit 3
        self.w_in = Connection(self.water_source, "out1", self.hp1.sc, "in2", label="w_in")
        self.w_sc_1 = Connection(self.hp1.sc, "out2", self.hp1.cond, "in2", label="w_hp1_sc")
        self.w_cond_1 = Connection(self.hp1.cond, "out2", self.hp1.dshh, "in2", label="w_hp1_cond")
        self.w_dshh_1 = Connection(self.hp1.dshh, "out2", self.hp2.sc, "in2", label="w_hp1_dshh")
        self.w_sc_2 = Connection(self.hp2.sc, "out2", self.hp2.cond, "in2", label="w_hp2_sc")
        self.w_cond_2 = Connection(self.hp2.cond, "out2", self.hp2.dshh, "in2", label="w_hp2_cond")
        self.w_dshh_2 = Connection(self.hp2.dshh, "out2", self.hp3.sc, "in2", label="w_hp2_dshh")
        self.w_sc_3 = Connection(self.hp3.sc, "out2", self.hp3.cond, "in2", label="w_hp3_sc")
        self.w_cond_3 = Connection(self.hp3.cond, "out2", self.hp3.dshh, "in2", label="w_hp3_cond")
        self.w_out = Connection(self.hp3.dshh, "out2", self.water_sink, "in1", label="w_hp3_dshh")
        self.nw.add_conns(
            self.w_in, self.w_sc_1, self.w_cond_1, self.w_dshh_1, self.w_sc_2, self.w_cond_2, self.w_dshh_2,
            self.w_sc_3, self.w_cond_3, self.w_out,
        )

        # water states for the results and the load shares
        self.water = {
            (1, "sc"): self.w_sc_1,
            (1, "cond"): self.w_cond_1,
            (1, "dshh"): self.w_dshh_1,
            (2, "sc"): self.w_sc_2,
            (2, "cond"): self.w_cond_2,
            (2, "dshh"): self.w_dshh_2,
            (3, "sc"): self.w_sc_3,
            (3, "cond"): self.w_cond_3,
            (3, "dshh"): self.w_out,
        }
        self.unit_boundaries = {1: self.w_dshh_1, 2: self.w_dshh_2}

    def set_specifications(self):
        # refrigerant cycles
        self.hp1.set_specifications()
        self.hp2.set_specifications()
        self.hp3.set_specifications()

        self._specify_sink_side()

        # heat source and district heating water temperatures
        self.src_in.set_attr(p=P_SOURCE, fluid={WATER: 1})
        self.set_source_temperatures(T_SOURCE)
        self.set_sink_temperatures(T_SINK)

    def _specify_sink_side(self):
        # heat exchangers to the district heating water
        self.hp1.dshh.set_attr(pr1=1, pr2=1)
        self.hp1.cond.set_attr(pr1=1, pr2=1, ttd_u=PINCH)
        self.hp1.sc.set_attr(pr1=1, pr2=1, ttd_l=PINCH)
        self.hp2.dshh.set_attr(pr1=1, pr2=1)
        self.hp2.cond.set_attr(pr1=1, pr2=1, ttd_u=PINCH)
        self.hp2.sc.set_attr(pr1=1, pr2=1, ttd_l=PINCH)
        self.hp3.dshh.set_attr(pr1=1, pr2=1)
        self.hp3.cond.set_attr(pr1=1, pr2=1, ttd_u=PINCH)
        self.hp3.sc.set_attr(pr1=1, pr2=1, ttd_l=PINCH)

        # district heating water
        self.w_in.set_attr(p=self.P_WATER, fluid={WATER: 1})


class HP21C3B(HP21Plant):
    """C 3B: three two-stage units."""

    units = ("B", "B", "B")
    load_share = (1 / 3, 1 / 3, 1 / 3)

    def _create_network(self):
        self.nw = self._network()

        # units
        self.hp1 = TwoStageUnit(self.nw, 1, self.sink_heat_exchanger)
        self.hp2 = TwoStageUnit(self.nw, 2, self.sink_heat_exchanger)
        self.hp3 = TwoStageUnit(self.nw, 3, self.sink_heat_exchanger)
        self.unit_blocks = {1: self.hp1, 2: self.hp2, 3: self.hp3}

        # heat source in series: unit 3, unit 2, unit 1
        self.source = Source("source inlet")
        self.source_sink = Sink("source outlet")
        self.src_in = Connection(self.source, "out1", self.hp3.evaporator, "in2", label="src_in")
        self.src_out_3 = Connection(self.hp3.evaporator, "out2", self.hp2.evaporator, "in2", label="src_hp3_out")
        self.src_out_2 = Connection(self.hp2.evaporator, "out2", self.hp1.evaporator, "in2", label="src_hp2_out")
        self.src_out_1 = Connection(self.hp1.evaporator, "out2", self.source_sink, "in1", label="src_hp1_out")
        self.nw.add_conns(self.src_in, self.src_out_3, self.src_out_2, self.src_out_1)
        self.src_out = self.src_out_1
        self.source_out = {3: self.src_out_3, 2: self.src_out_2, 1: self.src_out_1}

        self._create_water()

        # power
        self.grid = PowerSource("grid")
        self.bus = PowerBus("power distribution", num_in=1, num_out=6)
        self.e_grid = PowerConnection(self.grid, "power", self.bus, "power_in1", label="e_grid")
        self.e_lp_compressor_1 = PowerConnection(
            self.bus, "power_out1", self.hp1.lp_compressor, "power_in1", label="e_hp1 lp compressor"
        )
        self.e_hp_compressor_1 = PowerConnection(
            self.bus, "power_out2", self.hp1.hp_compressor, "power_in1", label="e_hp1 hp compressor"
        )
        self.e_lp_compressor_2 = PowerConnection(
            self.bus, "power_out3", self.hp2.lp_compressor, "power_in1", label="e_hp2 lp compressor"
        )
        self.e_hp_compressor_2 = PowerConnection(
            self.bus, "power_out4", self.hp2.hp_compressor, "power_in1", label="e_hp2 hp compressor"
        )
        self.e_lp_compressor_3 = PowerConnection(
            self.bus, "power_out5", self.hp3.lp_compressor, "power_in1", label="e_hp3 lp compressor"
        )
        self.e_hp_compressor_3 = PowerConnection(
            self.bus, "power_out6", self.hp3.hp_compressor, "power_in1", label="e_hp3 hp compressor"
        )
        self.nw.add_conns(
            self.e_grid, self.e_lp_compressor_1, self.e_hp_compressor_1, self.e_lp_compressor_2,
            self.e_hp_compressor_2, self.e_lp_compressor_3, self.e_hp_compressor_3,
        )

        self.set_specifications()

    def _create_water(self):
        """District heating water in series: per unit DSH,L - SC - COND - DSH,H."""
        self.water_source = Source("sink inlet")
        self.water_sink = Sink("sink outlet")

        # district heating water: unit 1, unit 2, unit 3
        self.w_in = Connection(self.water_source, "out1", self.hp1.dshl, "in2", label="w_in")
        self.w_dshl_1 = Connection(self.hp1.dshl, "out2", self.hp1.sc, "in2", label="w_hp1_dshl")
        self.w_sc_1 = Connection(self.hp1.sc, "out2", self.hp1.cond, "in2", label="w_hp1_sc")
        self.w_cond_1 = Connection(self.hp1.cond, "out2", self.hp1.dshh, "in2", label="w_hp1_cond")
        self.w_dshh_1 = Connection(self.hp1.dshh, "out2", self.hp2.dshl, "in2", label="w_hp1_dshh")
        self.w_dshl_2 = Connection(self.hp2.dshl, "out2", self.hp2.sc, "in2", label="w_hp2_dshl")
        self.w_sc_2 = Connection(self.hp2.sc, "out2", self.hp2.cond, "in2", label="w_hp2_sc")
        self.w_cond_2 = Connection(self.hp2.cond, "out2", self.hp2.dshh, "in2", label="w_hp2_cond")
        self.w_dshh_2 = Connection(self.hp2.dshh, "out2", self.hp3.dshl, "in2", label="w_hp2_dshh")
        self.w_dshl_3 = Connection(self.hp3.dshl, "out2", self.hp3.sc, "in2", label="w_hp3_dshl")
        self.w_sc_3 = Connection(self.hp3.sc, "out2", self.hp3.cond, "in2", label="w_hp3_sc")
        self.w_cond_3 = Connection(self.hp3.cond, "out2", self.hp3.dshh, "in2", label="w_hp3_cond")
        self.w_out = Connection(self.hp3.dshh, "out2", self.water_sink, "in1", label="w_hp3_dshh")
        self.nw.add_conns(
            self.w_in, self.w_dshl_1, self.w_sc_1, self.w_cond_1, self.w_dshh_1, self.w_dshl_2, self.w_sc_2,
            self.w_cond_2, self.w_dshh_2, self.w_dshl_3, self.w_sc_3, self.w_cond_3, self.w_out,
        )

        # water states for the results and the load shares
        self.water = {
            (1, "dshl"): self.w_dshl_1,
            (1, "sc"): self.w_sc_1,
            (1, "cond"): self.w_cond_1,
            (1, "dshh"): self.w_dshh_1,
            (2, "dshl"): self.w_dshl_2,
            (2, "sc"): self.w_sc_2,
            (2, "cond"): self.w_cond_2,
            (2, "dshh"): self.w_dshh_2,
            (3, "dshl"): self.w_dshl_3,
            (3, "sc"): self.w_sc_3,
            (3, "cond"): self.w_cond_3,
            (3, "dshh"): self.w_out,
        }
        self.unit_boundaries = {1: self.w_dshh_1, 2: self.w_dshh_2}

    def set_specifications(self):
        # refrigerant cycles
        self.hp1.set_specifications()
        self.hp2.set_specifications()
        self.hp3.set_specifications()

        self._specify_sink_side()

        # heat source and district heating water temperatures
        self.src_in.set_attr(p=P_SOURCE, fluid={WATER: 1})
        self.set_source_temperatures(T_SOURCE)
        self.set_sink_temperatures(T_SINK)

    def _specify_sink_side(self):
        # heat exchangers to the district heating water
        self.hp1.dshl.set_attr(pr1=1, pr2=1, ttd_l=PINCH)
        self.hp1.dshh.set_attr(pr1=1, pr2=1)
        self.hp1.cond.set_attr(pr1=1, pr2=1, ttd_u=PINCH)
        self.hp1.sc.set_attr(pr1=1, pr2=1, ttd_l=PINCH)
        self.hp2.dshl.set_attr(pr1=1, pr2=1, ttd_l=PINCH)
        self.hp2.dshh.set_attr(pr1=1, pr2=1)
        self.hp2.cond.set_attr(pr1=1, pr2=1, ttd_u=PINCH)
        self.hp2.sc.set_attr(pr1=1, pr2=1, ttd_l=PINCH)
        self.hp3.dshl.set_attr(pr1=1, pr2=1, ttd_l=PINCH)
        self.hp3.dshh.set_attr(pr1=1, pr2=1)
        self.hp3.cond.set_attr(pr1=1, pr2=1, ttd_u=PINCH)
        self.hp3.sc.set_attr(pr1=1, pr2=1, ttd_l=PINCH)

        # district heating water
        self.w_in.set_attr(p=self.P_WATER, fluid={WATER: 1})

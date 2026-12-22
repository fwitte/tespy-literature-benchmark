"""HP-19: eight ammonia heat pump configurations of Jørgensen, Ommen,
Markussen, Elmegaard (2019).

One :code:`ModelTemplate` per configuration of Table 1, built from one or
two units of three types: A is a one-stage cycle
(:py:class:`OneStageUnit`), B0 a two-stage cycle with an open intercooler
(:py:class:`TwoStageUnit`) and B a two-stage cycle with an open intercooler
and a low-stage desuperheater (:py:class:`TwoStageUnitDSHL`). The
refrigerant cycle of a unit is written once in its unit class, the
configurations list their units and write out the connections between
them.

Topology (see the unit classes for the states):

- Unit of type A: flooded evaporator (evap_in, evap_out), compressor with
  heat loss (suction - dis_w - dis), high-stage desuperheater DSH,H (dis -
  cond_in), condenser COND (cond_in - cond_out), subcooler SC (cond_out -
  sc_out), expansion valve (valve_in - valve_out). The suction is saturated
  (no superheater).
- Unit of type B0: flooded evaporator, low-stage compressor (lp_suction -
  lp_dis), open intercooler (it_in: mixture of lp_dis and hpv_out, it_liq:
  liquid to the low pressure valve, hp_suction: vapour to the high stage),
  high-stage compressor (hp_suction - hp_dis), DSH,H, COND, SC, high
  pressure valve (hpv_in - hpv_out) and low pressure valve (it_liq -
  lpv_out).
- Unit of type B: as B0 with the low-stage desuperheater DSH,L between
  low-stage compressor and intercooler (lp_dis - dshl_out).
- District heating water: in series, unit 1 at the water inlet, within a
  unit (DSH,L -) SC - COND - DSH,H.
- Heat source: one parallel branch per evaporator.
- All compressors are fed from one power bus.

Specifications (Sec. 2.1 to 2.3 of the paper):

- evaporator: source outlet minus evaporation temperature (ttd_l) 2.5 K,
  vapour quality 0.7 at the outlet of the evaporator tubes,
- compressors: isentropic efficiency 0.72 (one-stage and high stage) and
  0.70 (low stage), heat loss 10 % of the shaft work, motor efficiency 1
  (the COP uses the shaft power),
- intermediate pressure: geometric mean of evaporation and condensation
  pressure, limited to a saturation temperature of 43 degC,
- condenser: saturated vapour at the inlet, saturated liquid at the
  outlet, saturation temperature minus water outlet (ttd_u) 2.5 K,
- subcooler: refrigerant outlet minus water inlet (ttd_l) 2.5 K,
- DSH,L: refrigerant outlet minus water inlet (ttd_l) 2.5 K or 0.1 K
  superheat at the refrigerant outlet, whichever gives the higher outlet
  temperature; no load if the low-stage discharge is colder than the water,
- no pressure losses,
- water: 50 -> 80 degC, 5 bar, 1000 kW in total, equal load shares of the
  units (water enthalpy between the units),
- source: outlet 5 degC with 5 K glide in every branch, 5 bar.

The technical constraints of Sec. 2.3 are switching rules on a solved
network: :py:meth:`HP19Plant.reset_specifications` sets the default
specifications of a new operating point, and
:py:meth:`HP19Plant.apply_switching_rules` checks a solution and switches a
specification where a constraint is violated (solve again if it returns
True).
"""
import math

import pandas as pd

from tespy.components import CycleCloser
from tespy.components import HeatExchanger
from tespy.components import PowerBus
from tespy.components import PowerSource
from tespy.components import Sink
from tespy.components import Source
from tespy.components import Splitter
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
from fluids import T_sat
from fluids import p_sat
from plant import AmmoniaHeatPumpPlant

T_SINK = (50.0, 80.0)
SOURCE_GLIDE = 5.0
T_SOURCE = (10.0, 5.0)
P_SOURCE = 5.0
PINCH = 2.5
X_EVAPORATOR = 0.7
F_LOSS = 0.1
ETA_MOTOR = 1.0
ETA_S_SINGLE = 0.72
ETA_S_LOW = 0.70
ETA_S_HIGH = 0.72
T_INT_MAX = 43.0
DSHL_SUPERHEAT = 0.1


class OneStageUnit(Unit):
    """Refrigerant cycle of a unit of type A.

    The plant connects the heat source to :code:`evaporator` (in2, out2),
    the district heating water to :code:`sc`, :code:`cond` and :code:`dshh`
    (in2, out2) and the power to :code:`compressor` (power_in1).
    """

    def __init__(self, nw, number, sink_heat_exchanger):
        hp = f"hp{number}"

        # components
        self.evaporator = FloodedEvaporator(f"{hp} evaporator")
        self.compressor = CompressorWithHeatLoss(f"{hp} compressor")
        self.dshh = sink_heat_exchanger(f"{hp} dshh")
        self.cond = sink_heat_exchanger(f"{hp} cond")
        self.sc = sink_heat_exchanger(f"{hp} sc")
        self.cycle_closer = CycleCloser(f"{hp} cycle closer")
        self.valve = Valve(f"{hp} valve")

        # refrigerant
        self.suction = Connection(self.evaporator, "out1", self.compressor, "in1", label=f"{hp} suction")
        self.dis = Connection(self.compressor, "out1", self.dshh, "in1", label=f"{hp} dis")
        self.cond_in = Connection(self.dshh, "out1", self.cond, "in1", label=f"{hp} cond_in")
        self.cond_out = Connection(self.cond, "out1", self.sc, "in1", label=f"{hp} cond_out")
        self.sc_out = Connection(self.sc, "out1", self.cycle_closer, "in1", label=f"{hp} sc_out")
        self.valve_in = Connection(self.cycle_closer, "out1", self.valve, "in1", label=f"{hp} valve_in")
        self.valve_out = Connection(self.valve, "out1", self.evaporator, "in1", label=f"{hp} valve_out")
        nw.add_conns(
            self.suction, self.dis, self.cond_in, self.cond_out, self.sc_out, self.valve_in, self.valve_out,
        )

        # blocks with their internal connections and equations
        nw.add_subsystems(self.evaporator, self.compressor)
        nw.add_ude(self.compressor.heat_loss_equation)

        # tables for the results and the plant
        self.states = {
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
        # evaporator, saturated suction
        self.evaporator.evaporator.set_attr(pr1=1, ttd_l=PINCH)
        self.evaporator.evaporator_out.set_attr(x=X_EVAPORATOR)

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
    """Refrigerant cycle of a unit of type B0: two stages with an open
    intercooler, the low-stage discharge goes to the intercooler directly.

    The plant connects the heat source to :code:`evaporator` (in2, out2),
    the district heating water to :code:`sc`, :code:`cond` and :code:`dshh`
    (in2, out2) and the power to :code:`lp_compressor` and
    :code:`hp_compressor` (power_in1).
    """

    def __init__(self, nw, number, sink_heat_exchanger):
        hp = f"hp{number}"

        # components
        self.evaporator = FloodedEvaporator(f"{hp} evaporator")
        self.lp_compressor = CompressorWithHeatLoss(f"{hp} lp compressor")
        self.intercooler = OpenIntercooler(f"{hp} intercooler")
        self.lp_valve = Valve(f"{hp} lp valve")
        self.hp_compressor = CompressorWithHeatLoss(f"{hp} hp compressor")
        self.dshh = sink_heat_exchanger(f"{hp} dshh")
        self.cond = sink_heat_exchanger(f"{hp} cond")
        self.sc = sink_heat_exchanger(f"{hp} sc")
        self.cycle_closer = CycleCloser(f"{hp} cycle closer")
        self.hp_valve = Valve(f"{hp} hp valve")

        # refrigerant: low stage, intercooler, high stage
        self.lp_suction = Connection(self.evaporator, "out1", self.lp_compressor, "in1", label=f"{hp} lp_suction")
        self.lp_dis = Connection(self.lp_compressor, "out1", self.intercooler, "in1", label=f"{hp} lp_dis")
        self.it_liq = Connection(self.intercooler, "out1", self.lp_valve, "in1", label=f"{hp} it_liq")
        self.lpv_out = Connection(self.lp_valve, "out1", self.evaporator, "in1", label=f"{hp} lpv_out")
        self.hp_suction = Connection(self.intercooler, "out2", self.hp_compressor, "in1", label=f"{hp} hp_suction")
        self.hp_dis = Connection(self.hp_compressor, "out1", self.dshh, "in1", label=f"{hp} hp_dis")
        self.cond_in = Connection(self.dshh, "out1", self.cond, "in1", label=f"{hp} cond_in")
        self.cond_out = Connection(self.cond, "out1", self.sc, "in1", label=f"{hp} cond_out")
        self.sc_out = Connection(self.sc, "out1", self.cycle_closer, "in1", label=f"{hp} sc_out")
        self.hpv_in = Connection(self.cycle_closer, "out1", self.hp_valve, "in1", label=f"{hp} hpv_in")
        self.hpv_out = Connection(self.hp_valve, "out1", self.intercooler, "in2", label=f"{hp} hpv_out")
        nw.add_conns(
            self.lp_suction, self.lp_dis, self.it_liq, self.lpv_out, self.hp_suction, self.hp_dis,
            self.cond_in, self.cond_out, self.sc_out, self.hpv_in, self.hpv_out,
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

        # tables for the results and the plant
        self.states = {
            "lp_suction": self.lp_suction,
            "lp_dis_w": self.lp_compressor.discharge_adiabatic,
            "lp_dis": self.lp_dis,
            "it_in": self.intercooler.mixture,
            "it_liq": self.it_liq,
            "lpv_out": self.lpv_out,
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
        self.compressor_stages = {"low": self.lp_compressor, "high": self.hp_compressor}
        self.sink_side = {"dshh": self.dshh, "cond": self.cond, "sc": self.sc}
        self.hot_streams = [
            (self.dshh, self.hp_dis, self.cond_in),
            (self.cond, self.cond_in, self.cond_out),
            (self.sc, self.cond_out, self.sc_out),
        ]

    def set_specifications(self):
        # evaporator, saturated suction
        self.evaporator.evaporator.set_attr(pr1=1, ttd_l=PINCH)
        self.evaporator.evaporator_out.set_attr(x=X_EVAPORATOR)

        # low stage
        self.lp_compressor.compressor.set_attr(eta_s=ETA_S_LOW)
        self.lp_compressor.heat_loss.set_attr(pr=1)
        self.lp_compressor.heat_loss_equation.params["f_loss"] = F_LOSS
        self.lp_compressor.motor.set_attr(eta=ETA_MOTOR)

        # high stage
        self.hp_compressor.compressor.set_attr(eta_s=ETA_S_HIGH)
        self.hp_compressor.heat_loss.set_attr(pr=1)
        self.hp_compressor.heat_loss_equation.params["f_loss"] = F_LOSS
        self.hp_compressor.motor.set_attr(eta=ETA_MOTOR)

        # condenser states
        self.cond_in.set_attr(x=1)
        self.cond_out.set_attr(x=0)
        self.sc_out.set_attr(fluid={NH3: 1})


class TwoStageUnitDSHL(Unit):
    """Refrigerant cycle of a unit of type B: two stages with an open
    intercooler and a low-stage desuperheater.

    The plant connects the heat source to :code:`evaporator` (in2, out2),
    the district heating water to :code:`dshl`, :code:`sc`, :code:`cond`
    and :code:`dshh` (in2, out2) and the power to :code:`lp_compressor`
    and :code:`hp_compressor` (power_in1).
    """

    def __init__(self, nw, number, sink_heat_exchanger):
        hp = f"hp{number}"

        # components
        self.evaporator = FloodedEvaporator(f"{hp} evaporator")
        self.lp_compressor = CompressorWithHeatLoss(f"{hp} lp compressor")
        self.dshl = sink_heat_exchanger(f"{hp} dshl")
        self.intercooler = OpenIntercooler(f"{hp} intercooler")
        self.lp_valve = Valve(f"{hp} lp valve")
        self.hp_compressor = CompressorWithHeatLoss(f"{hp} hp compressor")
        self.dshh = sink_heat_exchanger(f"{hp} dshh")
        self.cond = sink_heat_exchanger(f"{hp} cond")
        self.sc = sink_heat_exchanger(f"{hp} sc")
        self.cycle_closer = CycleCloser(f"{hp} cycle closer")
        self.hp_valve = Valve(f"{hp} hp valve")

        # refrigerant: low stage, intercooler, high stage
        self.lp_suction = Connection(self.evaporator, "out1", self.lp_compressor, "in1", label=f"{hp} lp_suction")
        self.lp_dis = Connection(self.lp_compressor, "out1", self.dshl, "in1", label=f"{hp} lp_dis")
        self.dshl_out = Connection(self.dshl, "out1", self.intercooler, "in1", label=f"{hp} dshl_out")
        self.it_liq = Connection(self.intercooler, "out1", self.lp_valve, "in1", label=f"{hp} it_liq")
        self.lpv_out = Connection(self.lp_valve, "out1", self.evaporator, "in1", label=f"{hp} lpv_out")
        self.hp_suction = Connection(self.intercooler, "out2", self.hp_compressor, "in1", label=f"{hp} hp_suction")
        self.hp_dis = Connection(self.hp_compressor, "out1", self.dshh, "in1", label=f"{hp} hp_dis")
        self.cond_in = Connection(self.dshh, "out1", self.cond, "in1", label=f"{hp} cond_in")
        self.cond_out = Connection(self.cond, "out1", self.sc, "in1", label=f"{hp} cond_out")
        self.sc_out = Connection(self.sc, "out1", self.cycle_closer, "in1", label=f"{hp} sc_out")
        self.hpv_in = Connection(self.cycle_closer, "out1", self.hp_valve, "in1", label=f"{hp} hpv_in")
        self.hpv_out = Connection(self.hp_valve, "out1", self.intercooler, "in2", label=f"{hp} hpv_out")
        nw.add_conns(
            self.lp_suction, self.lp_dis, self.dshl_out, self.it_liq, self.lpv_out, self.hp_suction,
            self.hp_dis, self.cond_in, self.cond_out, self.sc_out, self.hpv_in, self.hpv_out,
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

        # tables for the results and the switching rules
        self.states = {
            "lp_suction": self.lp_suction,
            "lp_dis_w": self.lp_compressor.discharge_adiabatic,
            "lp_dis": self.lp_dis,
            "dshl_out": self.dshl_out,
            "it_in": self.intercooler.mixture,
            "it_liq": self.it_liq,
            "lpv_out": self.lpv_out,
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
        # evaporator, saturated suction
        self.evaporator.evaporator.set_attr(pr1=1, ttd_l=PINCH)
        self.evaporator.evaporator_out.set_attr(x=X_EVAPORATOR)

        # low stage
        self.lp_compressor.compressor.set_attr(eta_s=ETA_S_LOW)
        self.lp_compressor.heat_loss.set_attr(pr=1)
        self.lp_compressor.heat_loss_equation.params["f_loss"] = F_LOSS
        self.lp_compressor.motor.set_attr(eta=ETA_MOTOR)

        # high stage
        self.hp_compressor.compressor.set_attr(eta_s=ETA_S_HIGH)
        self.hp_compressor.heat_loss.set_attr(pr=1)
        self.hp_compressor.heat_loss_equation.params["f_loss"] = F_LOSS
        self.hp_compressor.motor.set_attr(eta=ETA_MOTOR)

        # condenser states
        self.cond_in.set_attr(x=1)
        self.cond_out.set_attr(x=0)
        self.sc_out.set_attr(fluid={NH3: 1})


class HP19Plant(AmmoniaHeatPumpPlant):
    """Shared inputs, switching rules and results of the configurations."""

    Q_SINK = 1000.0
    P_WATER = 5.0
    source_arrangement = "parallel"
    sink_heat_exchanger = HeatExchanger

    def __init__(self):
        super().__init__()
        self.reset_specifications()

    def _parameter_lookup(self):
        lookup = super()._parameter_lookup()
        lookup["T source out"] = {"get": lambda: self.T_source[1], "set": self.set_source_outlet_temperature}
        lookup["eta_L"] = {"get": self.lorenz_efficiency}
        return lookup

    def set_source_outlet_temperature(self, T_out):
        self.set_source_temperatures((T_out + SOURCE_GLIDE, T_out))

    # -- switching rules ------------------------------------------------------

    def reset_specifications(self):
        """Default specifications of a new operating point: geometric mean
        intermediate pressure, and at the low-stage desuperheater outlet the
        rule that is expected to bind. The pinch state lies in the two-phase
        region where the intermediate saturation is above the water inlet
        plus pinch, the superheat state crosses the water temperature in the
        opposite case. The estimate uses the geometric mean pressure from the
        boundary temperatures; the switching rules correct a wrong guess
        after the solve."""
        for ude in self.intermediate_pressure.values():
            ude.params["p_fixed"] = None
        for unit, (dshl, outlet) in self.low_stage_desuperheaters.items():
            T_w_in, T_w_out = self.unit_water_temperatures(unit)
            p_int = math.sqrt(p_sat(self.T_source[1] - PINCH) * p_sat(T_w_out + PINCH))
            T_int = min(T_sat(p_int), T_INT_MAX)
            dshl.set_attr(Q=None)
            if T_int + DSHL_SUPERHEAT > T_w_in + PINCH:
                dshl.set_attr(ttd_l=None)
                outlet.set_attr(td_dew=DSHL_SUPERHEAT)
            else:
                outlet.set_attr(td_dew=None)
                dshl.set_attr(ttd_l=PINCH)

    def apply_switching_rules(self):
        """Check the constraints of Sec. 2.3 on a solved network and switch
        the specification where one is violated. Returns True if a
        specification changed."""
        changed = False
        for unit, ude in self.intermediate_pressure.items():
            if ude.params["p_fixed"] is None and self.intermediate_saturation_temperature(unit) > T_INT_MAX + 1e-6:
                ude.params["p_fixed"] = p_sat(T_INT_MAX) * 1e5
                changed = True
        for dshl, outlet in self.low_stage_desuperheaters.values():
            # outlet = max(pinch temperature, saturation + superheat)
            if dshl.Q.is_set:
                continue
            if dshl.Q.val_SI > 0:
                # low-stage discharge colder than the water: the
                # desuperheater carries no load
                outlet.set_attr(td_dew=None)
                dshl.set_attr(ttd_l=None, Q=0)
                changed = True
            elif not outlet.td_dew.is_set and outlet.T.val_SI - outlet.calc_T_dew() < DSHL_SUPERHEAT - 1e-6:
                dshl.set_attr(ttd_l=None)
                outlet.set_attr(td_dew=DSHL_SUPERHEAT)
                changed = True
            elif outlet.td_dew.is_set and dshl.ttd_l.val_SI < PINCH - 1e-6:
                outlet.set_attr(td_dew=None)
                dshl.set_attr(ttd_l=PINCH)
                changed = True
        return changed

    # -- results --------------------------------------------------------------

    def lorenz_efficiency(self):
        """COP over the Lorenz COP in %, with the source outlet as source
        temperature. Table 3 of the paper is only reproduced with the outlet
        temperature, not with the mean temperature of the source."""
        T_ret, T_sup = (T + 273.15 for T in self.T_sink)
        T_h = (T_sup - T_ret) / math.log(T_sup / T_ret)
        cop_lorenz = T_h / (T_h - (self.T_source[1] + 273.15))
        return 100 * self.cop() / cop_lorenz

    def discharge_temperatures(self):
        return {
            (unit, state): c.T.val for (unit, state), c in self.states.items()
            if state in ("dis", "lp_dis", "hp_dis")
        }

    def kpis(self):
        row = {"COP": self.cop(), "eta_L": self.lorenz_efficiency()}
        return pd.DataFrame([row], index=pd.MultiIndex.from_tuples([(0, "plant")], names=["unit", "item"]))

    def result_tables(self):
        discharge = pd.DataFrame(
            [(unit, state, T) for (unit, state), T in self.discharge_temperatures().items()],
            columns=["unit", "item", "T"]
        ).set_index(["unit", "item"])
        return {"kpi": self.kpis(), "discharge": discharge}


class HP19Config1(HP19Plant):
    """Configuration 1: one-stage."""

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

        # no water states with a load share specification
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


class HP19Config2(HP19Plant):
    """Configuration 2: two-stage without DSH,L."""

    units = ("B0",)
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
        """District heating water in series: SC - COND - DSH,H."""
        self.water_source = Source("sink inlet")
        self.water_sink = Sink("sink outlet")

        # district heating water
        self.w_in = Connection(self.water_source, "out1", self.hp1.sc, "in2", label="w_in")
        self.w_sc_1 = Connection(self.hp1.sc, "out2", self.hp1.cond, "in2", label="w_hp1_sc")
        self.w_cond_1 = Connection(self.hp1.cond, "out2", self.hp1.dshh, "in2", label="w_hp1_cond")
        self.w_out = Connection(self.hp1.dshh, "out2", self.water_sink, "in1", label="w_hp1_dshh")
        self.nw.add_conns(self.w_in, self.w_sc_1, self.w_cond_1, self.w_out)

        # no water states with a load share specification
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


class HP19Config3(HP19Plant):
    """Configuration 3: two-stage with DSH,L."""

    units = ("B",)
    load_share = (1.0,)

    def _create_network(self):
        self.nw = self._network()

        # units
        self.hp1 = TwoStageUnitDSHL(self.nw, 1, self.sink_heat_exchanger)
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

        # no water states with a load share specification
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
        # heat exchangers to the district heating water, reset_specifications decides on the one of DSH,L
        self.hp1.dshl.set_attr(pr1=1, pr2=1, ttd_l=PINCH)
        self.hp1.dshh.set_attr(pr1=1, pr2=1)
        self.hp1.cond.set_attr(pr1=1, pr2=1, ttd_u=PINCH)
        self.hp1.sc.set_attr(pr1=1, pr2=1, ttd_l=PINCH)

        # district heating water
        self.w_in.set_attr(p=self.P_WATER, fluid={WATER: 1})


class HP19Config4(HP19Plant):
    """Configuration 4: one-stage + one-stage."""

    units = ("A", "A")
    load_share = (1 / 2, 1 / 2)

    def _create_network(self):
        self.nw = self._network()

        # units
        self.hp1 = OneStageUnit(self.nw, 1, self.sink_heat_exchanger)
        self.hp2 = OneStageUnit(self.nw, 2, self.sink_heat_exchanger)
        self.unit_blocks = {1: self.hp1, 2: self.hp2}

        # heat source in parallel
        self.source = Source("source inlet")
        self.source_splitter = Splitter("source splitter", num_out=2)
        self.source_sink_1 = Sink("source outlet 1")
        self.source_sink_2 = Sink("source outlet 2")
        self.src_in = Connection(self.source, "out1", self.source_splitter, "in1", label="src_in")
        self.src_in_1 = Connection(self.source_splitter, "out1", self.hp1.evaporator, "in2", label="src_hp1_in")
        self.src_out_1 = Connection(self.hp1.evaporator, "out2", self.source_sink_1, "in1", label="src_hp1_out")
        self.src_in_2 = Connection(self.source_splitter, "out2", self.hp2.evaporator, "in2", label="src_hp2_in")
        self.src_out_2 = Connection(self.hp2.evaporator, "out2", self.source_sink_2, "in1", label="src_hp2_out")
        self.nw.add_conns(self.src_in, self.src_in_1, self.src_out_1, self.src_in_2, self.src_out_2)
        self.src_out = self.src_out_1
        self.source_out = {1: self.src_out_1, 2: self.src_out_2}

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
        self.nw.add_conns(self.w_in, self.w_sc_1, self.w_cond_1, self.w_dshh_1, self.w_sc_2, self.w_cond_2, self.w_out)

        # water states with a load share specification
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


class HP19Config5(HP19Plant):
    """Configuration 5: two-stage + two-stage without DSH,L."""

    units = ("B0", "B0")
    load_share = (1 / 2, 1 / 2)

    def _create_network(self):
        self.nw = self._network()

        # units
        self.hp1 = TwoStageUnit(self.nw, 1, self.sink_heat_exchanger)
        self.hp2 = TwoStageUnit(self.nw, 2, self.sink_heat_exchanger)
        self.unit_blocks = {1: self.hp1, 2: self.hp2}

        # heat source in parallel
        self.source = Source("source inlet")
        self.source_splitter = Splitter("source splitter", num_out=2)
        self.source_sink_1 = Sink("source outlet 1")
        self.source_sink_2 = Sink("source outlet 2")
        self.src_in = Connection(self.source, "out1", self.source_splitter, "in1", label="src_in")
        self.src_in_1 = Connection(self.source_splitter, "out1", self.hp1.evaporator, "in2", label="src_hp1_in")
        self.src_out_1 = Connection(self.hp1.evaporator, "out2", self.source_sink_1, "in1", label="src_hp1_out")
        self.src_in_2 = Connection(self.source_splitter, "out2", self.hp2.evaporator, "in2", label="src_hp2_in")
        self.src_out_2 = Connection(self.hp2.evaporator, "out2", self.source_sink_2, "in1", label="src_hp2_out")
        self.nw.add_conns(self.src_in, self.src_in_1, self.src_out_1, self.src_in_2, self.src_out_2)
        self.src_out = self.src_out_1
        self.source_out = {1: self.src_out_1, 2: self.src_out_2}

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
            self.e_grid, self.e_lp_compressor_1, self.e_hp_compressor_1, self.e_lp_compressor_2, self.e_hp_compressor_2,
        )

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
        self.nw.add_conns(self.w_in, self.w_sc_1, self.w_cond_1, self.w_dshh_1, self.w_sc_2, self.w_cond_2, self.w_out)

        # water states with a load share specification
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


class HP19Config6(HP19Plant):
    """Configuration 6: two-stage + two-stage with DSH,L."""

    units = ("B", "B")
    load_share = (1 / 2, 1 / 2)

    def _create_network(self):
        self.nw = self._network()

        # units
        self.hp1 = TwoStageUnitDSHL(self.nw, 1, self.sink_heat_exchanger)
        self.hp2 = TwoStageUnitDSHL(self.nw, 2, self.sink_heat_exchanger)
        self.unit_blocks = {1: self.hp1, 2: self.hp2}

        # heat source in parallel
        self.source = Source("source inlet")
        self.source_splitter = Splitter("source splitter", num_out=2)
        self.source_sink_1 = Sink("source outlet 1")
        self.source_sink_2 = Sink("source outlet 2")
        self.src_in = Connection(self.source, "out1", self.source_splitter, "in1", label="src_in")
        self.src_in_1 = Connection(self.source_splitter, "out1", self.hp1.evaporator, "in2", label="src_hp1_in")
        self.src_out_1 = Connection(self.hp1.evaporator, "out2", self.source_sink_1, "in1", label="src_hp1_out")
        self.src_in_2 = Connection(self.source_splitter, "out2", self.hp2.evaporator, "in2", label="src_hp2_in")
        self.src_out_2 = Connection(self.hp2.evaporator, "out2", self.source_sink_2, "in1", label="src_hp2_out")
        self.nw.add_conns(self.src_in, self.src_in_1, self.src_out_1, self.src_in_2, self.src_out_2)
        self.src_out = self.src_out_1
        self.source_out = {1: self.src_out_1, 2: self.src_out_2}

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
            self.e_grid, self.e_lp_compressor_1, self.e_hp_compressor_1, self.e_lp_compressor_2, self.e_hp_compressor_2,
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

        # water states with a load share specification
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
        # heat exchangers to the district heating water, reset_specifications decides on the one of DSH,L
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


class HP19Config7(HP19Plant):
    """Configuration 7: one-stage + two-stage without DSH,L."""

    units = ("A", "B0")
    load_share = (1 / 2, 1 / 2)

    def _create_network(self):
        self.nw = self._network()

        # units
        self.hp1 = OneStageUnit(self.nw, 1, self.sink_heat_exchanger)
        self.hp2 = TwoStageUnit(self.nw, 2, self.sink_heat_exchanger)
        self.unit_blocks = {1: self.hp1, 2: self.hp2}

        # heat source in parallel
        self.source = Source("source inlet")
        self.source_splitter = Splitter("source splitter", num_out=2)
        self.source_sink_1 = Sink("source outlet 1")
        self.source_sink_2 = Sink("source outlet 2")
        self.src_in = Connection(self.source, "out1", self.source_splitter, "in1", label="src_in")
        self.src_in_1 = Connection(self.source_splitter, "out1", self.hp1.evaporator, "in2", label="src_hp1_in")
        self.src_out_1 = Connection(self.hp1.evaporator, "out2", self.source_sink_1, "in1", label="src_hp1_out")
        self.src_in_2 = Connection(self.source_splitter, "out2", self.hp2.evaporator, "in2", label="src_hp2_in")
        self.src_out_2 = Connection(self.hp2.evaporator, "out2", self.source_sink_2, "in1", label="src_hp2_out")
        self.nw.add_conns(self.src_in, self.src_in_1, self.src_out_1, self.src_in_2, self.src_out_2)
        self.src_out = self.src_out_1
        self.source_out = {1: self.src_out_1, 2: self.src_out_2}

        self._create_water()

        # power
        self.grid = PowerSource("grid")
        self.bus = PowerBus("power distribution", num_in=1, num_out=3)
        self.e_grid = PowerConnection(self.grid, "power", self.bus, "power_in1", label="e_grid")
        self.e_compressor_1 = PowerConnection(
            self.bus, "power_out1", self.hp1.compressor, "power_in1", label="e_hp1 compressor"
        )
        self.e_lp_compressor_2 = PowerConnection(
            self.bus, "power_out2", self.hp2.lp_compressor, "power_in1", label="e_hp2 lp compressor"
        )
        self.e_hp_compressor_2 = PowerConnection(
            self.bus, "power_out3", self.hp2.hp_compressor, "power_in1", label="e_hp2 hp compressor"
        )
        self.nw.add_conns(self.e_grid, self.e_compressor_1, self.e_lp_compressor_2, self.e_hp_compressor_2)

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
        self.nw.add_conns(self.w_in, self.w_sc_1, self.w_cond_1, self.w_dshh_1, self.w_sc_2, self.w_cond_2, self.w_out)

        # water states with a load share specification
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


class HP19Config8(HP19Plant):
    """Configuration 8: one-stage + two-stage with DSH,L."""

    units = ("A", "B")
    load_share = (1 / 2, 1 / 2)

    def _create_network(self):
        self.nw = self._network()

        # units
        self.hp1 = OneStageUnit(self.nw, 1, self.sink_heat_exchanger)
        self.hp2 = TwoStageUnitDSHL(self.nw, 2, self.sink_heat_exchanger)
        self.unit_blocks = {1: self.hp1, 2: self.hp2}

        # heat source in parallel
        self.source = Source("source inlet")
        self.source_splitter = Splitter("source splitter", num_out=2)
        self.source_sink_1 = Sink("source outlet 1")
        self.source_sink_2 = Sink("source outlet 2")
        self.src_in = Connection(self.source, "out1", self.source_splitter, "in1", label="src_in")
        self.src_in_1 = Connection(self.source_splitter, "out1", self.hp1.evaporator, "in2", label="src_hp1_in")
        self.src_out_1 = Connection(self.hp1.evaporator, "out2", self.source_sink_1, "in1", label="src_hp1_out")
        self.src_in_2 = Connection(self.source_splitter, "out2", self.hp2.evaporator, "in2", label="src_hp2_in")
        self.src_out_2 = Connection(self.hp2.evaporator, "out2", self.source_sink_2, "in1", label="src_hp2_out")
        self.nw.add_conns(self.src_in, self.src_in_1, self.src_out_1, self.src_in_2, self.src_out_2)
        self.src_out = self.src_out_1
        self.source_out = {1: self.src_out_1, 2: self.src_out_2}

        self._create_water()

        # power
        self.grid = PowerSource("grid")
        self.bus = PowerBus("power distribution", num_in=1, num_out=3)
        self.e_grid = PowerConnection(self.grid, "power", self.bus, "power_in1", label="e_grid")
        self.e_compressor_1 = PowerConnection(
            self.bus, "power_out1", self.hp1.compressor, "power_in1", label="e_hp1 compressor"
        )
        self.e_lp_compressor_2 = PowerConnection(
            self.bus, "power_out2", self.hp2.lp_compressor, "power_in1", label="e_hp2 lp compressor"
        )
        self.e_hp_compressor_2 = PowerConnection(
            self.bus, "power_out3", self.hp2.hp_compressor, "power_in1", label="e_hp2 hp compressor"
        )
        self.nw.add_conns(self.e_grid, self.e_compressor_1, self.e_lp_compressor_2, self.e_hp_compressor_2)

        self.set_specifications()

    def _create_water(self):
        """District heating water in series: unit 1 SC - COND - DSH,H, unit 2
        DSH,L - SC - COND - DSH,H."""
        self.water_source = Source("sink inlet")
        self.water_sink = Sink("sink outlet")

        # district heating water: unit 1, unit 2
        self.w_in = Connection(self.water_source, "out1", self.hp1.sc, "in2", label="w_in")
        self.w_sc_1 = Connection(self.hp1.sc, "out2", self.hp1.cond, "in2", label="w_hp1_sc")
        self.w_cond_1 = Connection(self.hp1.cond, "out2", self.hp1.dshh, "in2", label="w_hp1_cond")
        self.w_dshh_1 = Connection(self.hp1.dshh, "out2", self.hp2.dshl, "in2", label="w_hp1_dshh")
        self.w_dshl_2 = Connection(self.hp2.dshl, "out2", self.hp2.sc, "in2", label="w_hp2_dshl")
        self.w_sc_2 = Connection(self.hp2.sc, "out2", self.hp2.cond, "in2", label="w_hp2_sc")
        self.w_cond_2 = Connection(self.hp2.cond, "out2", self.hp2.dshh, "in2", label="w_hp2_cond")
        self.w_out = Connection(self.hp2.dshh, "out2", self.water_sink, "in1", label="w_hp2_dshh")
        self.nw.add_conns(
            self.w_in, self.w_sc_1, self.w_cond_1, self.w_dshh_1, self.w_dshl_2, self.w_sc_2, self.w_cond_2, self.w_out,
        )

        # water states with a load share specification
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
        # heat exchangers to the district heating water, reset_specifications decides on the one of DSH,L
        self.hp1.dshh.set_attr(pr1=1, pr2=1)
        self.hp1.cond.set_attr(pr1=1, pr2=1, ttd_u=PINCH)
        self.hp1.sc.set_attr(pr1=1, pr2=1, ttd_l=PINCH)
        self.hp2.dshl.set_attr(pr1=1, pr2=1, ttd_l=PINCH)
        self.hp2.dshh.set_attr(pr1=1, pr2=1)
        self.hp2.cond.set_attr(pr1=1, pr2=1, ttd_u=PINCH)
        self.hp2.sc.set_attr(pr1=1, pr2=1, ttd_l=PINCH)

        # district heating water
        self.w_in.set_attr(p=self.P_WATER, fluid={WATER: 1})

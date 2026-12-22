"""HP-18: two serial two-stage ammonia heat pumps with oil-flooded screw
compressors of Jørgensen et al. (2018) and the district heating side
networks HEN (1) to (3).

One :code:`ModelTemplate` per heat exchanger network. The two units have
the same refrigerant cycle, which is written once in its unit class
(:py:class:`TwoStageUnit`; :py:class:`TwoStageUnitSplitDSHH` is unit 1 of
HEN (3) with the high-stage desuperheater in two parts). The templates list
their units and write out the connections between them: the heat source,
the power and the water network, which is what differs between the HEN.

Topology:

- Unit (Fig. 3): flooded evaporator (evap_in, evap_out), oil-flooded
  low-stage compressor (lp_suction - lp_dis), low-stage desuperheater DSH,L
  (lp_dis - dshl_out), open intercooler (it_in: mixture of dshl_out and
  hpv_out, it_liq: liquid to the low pressure valve, hp_suction: vapour to
  the high stage), oil-flooded high-stage compressor (hp_suction - hp_dis),
  high-stage desuperheater DSH,H (hp_dis - cond_in), condenser COND
  (cond_in - cond_out), subcooler SC (cond_out - sc_out), high pressure
  valve (hpv_in - hpv_out) and low pressure valve (it_liq - lpv_out). The
  oil enters each compressor from a source, leaves it in thermal
  equilibrium with the refrigerant and is cooled by the district heating
  water in the oil coolers OC,L (low stage) and OC,H (high stage).
- Unit 1 of HEN (3): DSH,H in two parts, DSH,H B (hp_dis - dshhb_out) and
  DSH,H A (dshhb_out - cond_in).
- Heat source: one parallel branch per evaporator.
- District heating water, HEN (1), Fig. 2: all twelve heat exchangers in
  series.
- HEN (2), Fig. 6a: three groups of parallel heat exchangers with the
  condensers in between.
- HEN (3), Fig. 6b: main path SC,1 - COND,1 - DSH,H,1 A, mixed with SC,2,
  then COND,2 and the split into DSH,H,1 B and DSH,H,2; the low-stage
  desuperheaters and the oil coolers in parallel to the main path.

Specifications (Sec. 2.1 and Table 2 of the paper):

- evaporator: source outlet minus evaporation temperature (ttd_l) 3 K,
  vapour quality 0.7 at the outlet of the evaporator tubes, saturated
  suction,
- compressors: isentropic efficiency 0.75, motor efficiency 1; oil inlet
  70 degC with the oil flows of Table 2, oil outlet in thermal equilibrium
  with the refrigerant (ttd_u = 0 of the parallel flow contact), oil
  cooled back to 70 degC in the oil coolers,
- intermediate pressure: saturation pressure at the intermediate
  temperature T_m (parameter "T_m"), or the geometric mean of evaporation
  and condensation pressure,
- condenser: saturated vapour at the inlet, saturated liquid at the
  outlet, saturation temperature minus water outlet (ttd_u) 3 K,
- subcooler and DSH,L: refrigerant outlet minus water inlet (ttd_l) 3 K,
- no pressure losses,
- unit 1 delivers 45 % of the heat (load share equation over all its heat
  exchangers to the water),
- parallel water branches are balanced by isothermal mixing (p. 7), except
  the subcooler of unit 2 in HEN (3), whose outlet is set by a second
  pinch (ttd_u), and DSH,H B of unit 1 with a pinch at its refrigerant
  outlet (ttd_l),
- water: 50 -> 80 degC, 5 bar, 5000 kW in total,
- source: 4 -> 0.5 degC in every branch, 5 bar.

The pinch target of the cycles (HENopt) is in :code:`targets.py`. It
replaces the water network (:code:`_create_water`), the load share equation
(:code:`_create_load_share`) and the specifications of the heat exchangers
on the water side (:code:`_specify_sink_side`) of :py:class:`HP18HEN1`.
"""
import warnings
from math import nan

import numpy as np
import pandas as pd

from tespy.components import CycleCloser
from tespy.components import HeatExchanger
from tespy.components import Merge
from tespy.components import PowerBus
from tespy.components import PowerSource
from tespy.components import Sink
from tespy.components import Source
from tespy.components import Splitter
from tespy.components import Valve
from tespy.connections import Connection
from tespy.connections import PowerConnection
from tespy.connections import Ref
from tespy.tools import UserDefinedEquation
from tespy.tools.fluid_properties.wrappers import IncompressibleFluidWrapper

from blocks import FloodedEvaporator
from blocks import OilFloodedCompressor
from blocks import OpenIntercooler
from blocks import Unit
from blocks import geometric_mean_dependents
from blocks import geometric_mean_func
from fluids import NH3
from fluids import WATER
from fluids import p_sat
from plant import AmmoniaHeatPumpPlant
from plant import load_share_dependents
from plant import load_share_func
from reference_hp18 import OIL_CP
from reference_hp18 import OIL_FLOW
from reference_hp18 import OIL_RHO
from reference_hp18 import OIL_T
from reference_hp18 import OIL_T_DATA

# the oil wrapper fits linear functions through constant data
warnings.filterwarnings("ignore", message="Polyfit may be poorly conditioned")

T_SINK = (50.0, 80.0)
T_SOURCE = (4.0, 0.5)
P_SOURCE = 5.0
SHARE_1 = 0.45
PINCH = 3.0
X_EVAPORATOR = 0.7
ETA_MOTOR = 1.0
ETA_S_LOW = 0.75
ETA_S_HIGH = 0.75
OIL = "oil"
OIL_P = 10.0
OIL_DATA = {
    "temperature_data": np.array(OIL_T_DATA),
    "heat_capacity_data": np.array(OIL_CP),
    "density_data": np.array([OIL_RHO, OIL_RHO]),
    "viscosity_data": np.array([0.02, 0.02]),
}


class TwoStageUnit(Unit):
    """Refrigerant cycle of a unit (Fig. 3): two stages with oil-flooded
    compressors, an open intercooler and a low-stage desuperheater, and the
    oil of both compressors with its coolers.

    The plant connects the heat source to :code:`evaporator` (in2, out2),
    the district heating water to :code:`dshl`, :code:`dshh`, :code:`cond`,
    :code:`sc`, :code:`ocl` and :code:`och` (in2, out2) and the power to
    :code:`lp_compressor` and :code:`hp_compressor` (power_in1).
    """

    def __init__(self, nw, number, sink_heat_exchanger):
        self.number = number
        hp = f"hp{number}"

        # components
        self.evaporator = FloodedEvaporator(f"{hp} evaporator")
        self.lp_compressor = OilFloodedCompressor(f"{hp} lp compressor")
        self.dshl = sink_heat_exchanger(f"{hp} dshl")
        self.intercooler = OpenIntercooler(f"{hp} intercooler")
        self.lp_valve = Valve(f"{hp} lp valve")
        self.hp_compressor = OilFloodedCompressor(f"{hp} hp compressor")
        self.dshh = sink_heat_exchanger(f"{hp} dshh")
        self.cond = sink_heat_exchanger(f"{hp} cond")
        self.sc = sink_heat_exchanger(f"{hp} sc")
        self.cycle_closer = CycleCloser(f"{hp} cycle closer")
        self.hp_valve = Valve(f"{hp} hp valve")
        self.ocl = sink_heat_exchanger(f"{hp} ocl")
        self.och = sink_heat_exchanger(f"{hp} och")
        self.lp_oil_outlet = Sink(f"{hp} lp oil outlet")
        self.hp_oil_outlet = Sink(f"{hp} hp oil outlet")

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

        # oil from the compressors through the oil coolers
        self.lp_oil_hot = Connection(self.lp_compressor, "out2", self.ocl, "in1", label=f"{hp} lp_oil_hot")
        self.lp_oil_out = Connection(self.ocl, "out1", self.lp_oil_outlet, "in1", label=f"{hp} lp_oil_out")
        self.hp_oil_hot = Connection(self.hp_compressor, "out2", self.och, "in1", label=f"{hp} hp_oil_hot")
        self.hp_oil_out = Connection(self.och, "out1", self.hp_oil_outlet, "in1", label=f"{hp} hp_oil_out")
        nw.add_conns(self.lp_oil_hot, self.lp_oil_out, self.hp_oil_hot, self.hp_oil_out)

        # blocks with their internal connections and equations
        nw.add_subsystems(self.evaporator, self.lp_compressor, self.intercooler, self.hp_compressor)
        self.intermediate = self.intercooler.mixture
        self.intermediate_pressure = UserDefinedEquation(
            f"{hp} intermediate pressure", geometric_mean_func, geometric_mean_dependents,
            conns=[self.intermediate, self.evaporator.evaporator_in, self.cond_in],
            params={"p_fixed": None}, infer_composition=False
        )
        nw.add_ude(self.intermediate_pressure)

        # tables for the results and the pinch target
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
        self.sink_side = {
            "dshl": self.dshl, "dshh": self.dshh, "cond": self.cond, "sc": self.sc,
            "ocl": self.ocl, "och": self.och,
        }
        self.hot_streams = [
            (self.dshl, self.lp_dis, self.dshl_out),
            (self.dshh, self.hp_dis, self.cond_in),
            (self.cond, self.cond_in, self.cond_out),
            (self.sc, self.cond_out, self.sc_out),
            (self.ocl, self.lp_oil_hot, self.lp_oil_out),
            (self.och, self.hp_oil_hot, self.hp_oil_out),
        ]

    def set_specifications(self):
        # evaporator, saturated suction
        self.evaporator.evaporator.set_attr(pr1=1, ttd_l=PINCH)
        self.evaporator.evaporator_out.set_attr(x=X_EVAPORATOR)

        # low stage with its oil
        self.lp_compressor.compressor.set_attr(eta_s=ETA_S_LOW)
        self.lp_compressor.oil_contact.set_attr(pr1=1, pr2=1, ttd_u=0)
        self.lp_compressor.oil_in.set_attr(
            fluid={OIL: 1}, fluid_engines={OIL: IncompressibleFluidWrapper},
            fluid_wrapper_kwargs={OIL: OIL_DATA}, T=OIL_T, p=OIL_P,
            m=OIL_FLOW[self.number]["low"] / 60e3 * OIL_RHO
        )
        self.lp_oil_out.set_attr(T=OIL_T)
        self.lp_compressor.motor.set_attr(eta=ETA_MOTOR)

        # high stage with its oil
        self.hp_compressor.compressor.set_attr(eta_s=ETA_S_HIGH)
        self.hp_compressor.oil_contact.set_attr(pr1=1, pr2=1, ttd_u=0)
        self.hp_compressor.oil_in.set_attr(
            fluid={OIL: 1}, fluid_engines={OIL: IncompressibleFluidWrapper},
            fluid_wrapper_kwargs={OIL: OIL_DATA}, T=OIL_T, p=OIL_P,
            m=OIL_FLOW[self.number]["high"] / 60e3 * OIL_RHO
        )
        self.hp_oil_out.set_attr(T=OIL_T)
        self.hp_compressor.motor.set_attr(eta=ETA_MOTOR)

        # condenser states
        self.cond_in.set_attr(x=1)
        self.cond_out.set_attr(x=0)
        self.sc_out.set_attr(fluid={NH3: 1})


class TwoStageUnitSplitDSHH(Unit):
    """Refrigerant cycle of unit 1 in HEN (3): as :py:class:`TwoStageUnit`
    with the high-stage desuperheater in two parts, DSH,H B at the
    compressor discharge and DSH,H A before the condenser.

    The plant connects the heat source to :code:`evaporator` (in2, out2),
    the district heating water to :code:`dshl`, :code:`dshhb`, :code:`dshh`
    (DSH,H A), :code:`cond`, :code:`sc`, :code:`ocl` and :code:`och` (in2,
    out2) and the power to :code:`lp_compressor` and :code:`hp_compressor`
    (power_in1).
    """

    def __init__(self, nw, number, sink_heat_exchanger):
        self.number = number
        hp = f"hp{number}"

        # components
        self.evaporator = FloodedEvaporator(f"{hp} evaporator")
        self.lp_compressor = OilFloodedCompressor(f"{hp} lp compressor")
        self.dshl = sink_heat_exchanger(f"{hp} dshl")
        self.intercooler = OpenIntercooler(f"{hp} intercooler")
        self.lp_valve = Valve(f"{hp} lp valve")
        self.hp_compressor = OilFloodedCompressor(f"{hp} hp compressor")
        self.dshhb = sink_heat_exchanger(f"{hp} dshhb")
        self.dshh = sink_heat_exchanger(f"{hp} dshh")
        self.cond = sink_heat_exchanger(f"{hp} cond")
        self.sc = sink_heat_exchanger(f"{hp} sc")
        self.cycle_closer = CycleCloser(f"{hp} cycle closer")
        self.hp_valve = Valve(f"{hp} hp valve")
        self.ocl = sink_heat_exchanger(f"{hp} ocl")
        self.och = sink_heat_exchanger(f"{hp} och")
        self.lp_oil_outlet = Sink(f"{hp} lp oil outlet")
        self.hp_oil_outlet = Sink(f"{hp} hp oil outlet")

        # refrigerant: low stage, intercooler, high stage
        self.lp_suction = Connection(self.evaporator, "out1", self.lp_compressor, "in1", label=f"{hp} lp_suction")
        self.lp_dis = Connection(self.lp_compressor, "out1", self.dshl, "in1", label=f"{hp} lp_dis")
        self.dshl_out = Connection(self.dshl, "out1", self.intercooler, "in1", label=f"{hp} dshl_out")
        self.it_liq = Connection(self.intercooler, "out1", self.lp_valve, "in1", label=f"{hp} it_liq")
        self.lpv_out = Connection(self.lp_valve, "out1", self.evaporator, "in1", label=f"{hp} lpv_out")
        self.hp_suction = Connection(self.intercooler, "out2", self.hp_compressor, "in1", label=f"{hp} hp_suction")
        self.hp_dis = Connection(self.hp_compressor, "out1", self.dshhb, "in1", label=f"{hp} hp_dis")
        self.dshhb_out = Connection(self.dshhb, "out1", self.dshh, "in1", label=f"{hp} dshhb_out")
        self.cond_in = Connection(self.dshh, "out1", self.cond, "in1", label=f"{hp} cond_in")
        self.cond_out = Connection(self.cond, "out1", self.sc, "in1", label=f"{hp} cond_out")
        self.sc_out = Connection(self.sc, "out1", self.cycle_closer, "in1", label=f"{hp} sc_out")
        self.hpv_in = Connection(self.cycle_closer, "out1", self.hp_valve, "in1", label=f"{hp} hpv_in")
        self.hpv_out = Connection(self.hp_valve, "out1", self.intercooler, "in2", label=f"{hp} hpv_out")
        nw.add_conns(
            self.lp_suction, self.lp_dis, self.dshl_out, self.it_liq, self.lpv_out, self.hp_suction,
            self.hp_dis, self.dshhb_out, self.cond_in, self.cond_out, self.sc_out, self.hpv_in, self.hpv_out,
        )

        # oil from the compressors through the oil coolers
        self.lp_oil_hot = Connection(self.lp_compressor, "out2", self.ocl, "in1", label=f"{hp} lp_oil_hot")
        self.lp_oil_out = Connection(self.ocl, "out1", self.lp_oil_outlet, "in1", label=f"{hp} lp_oil_out")
        self.hp_oil_hot = Connection(self.hp_compressor, "out2", self.och, "in1", label=f"{hp} hp_oil_hot")
        self.hp_oil_out = Connection(self.och, "out1", self.hp_oil_outlet, "in1", label=f"{hp} hp_oil_out")
        nw.add_conns(self.lp_oil_hot, self.lp_oil_out, self.hp_oil_hot, self.hp_oil_out)

        # blocks with their internal connections and equations
        nw.add_subsystems(self.evaporator, self.lp_compressor, self.intercooler, self.hp_compressor)
        self.intermediate = self.intercooler.mixture
        self.intermediate_pressure = UserDefinedEquation(
            f"{hp} intermediate pressure", geometric_mean_func, geometric_mean_dependents,
            conns=[self.intermediate, self.evaporator.evaporator_in, self.cond_in],
            params={"p_fixed": None}, infer_composition=False
        )
        nw.add_ude(self.intermediate_pressure)

        # tables for the results and the pinch target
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
            "dshhb_out": self.dshhb_out,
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
        self.sink_side = {
            "dshl": self.dshl, "dshhb": self.dshhb, "dshh": self.dshh, "cond": self.cond, "sc": self.sc,
            "ocl": self.ocl, "och": self.och,
        }
        self.hot_streams = [
            (self.dshl, self.lp_dis, self.dshl_out),
            (self.dshhb, self.hp_dis, self.dshhb_out),
            (self.dshh, self.dshhb_out, self.cond_in),
            (self.cond, self.cond_in, self.cond_out),
            (self.sc, self.cond_out, self.sc_out),
            (self.ocl, self.lp_oil_hot, self.lp_oil_out),
            (self.och, self.hp_oil_hot, self.hp_oil_out),
        ]

    def set_specifications(self):
        # evaporator, saturated suction
        self.evaporator.evaporator.set_attr(pr1=1, ttd_l=PINCH)
        self.evaporator.evaporator_out.set_attr(x=X_EVAPORATOR)

        # low stage with its oil
        self.lp_compressor.compressor.set_attr(eta_s=ETA_S_LOW)
        self.lp_compressor.oil_contact.set_attr(pr1=1, pr2=1, ttd_u=0)
        self.lp_compressor.oil_in.set_attr(
            fluid={OIL: 1}, fluid_engines={OIL: IncompressibleFluidWrapper},
            fluid_wrapper_kwargs={OIL: OIL_DATA}, T=OIL_T, p=OIL_P,
            m=OIL_FLOW[self.number]["low"] / 60e3 * OIL_RHO
        )
        self.lp_oil_out.set_attr(T=OIL_T)
        self.lp_compressor.motor.set_attr(eta=ETA_MOTOR)

        # high stage with its oil
        self.hp_compressor.compressor.set_attr(eta_s=ETA_S_HIGH)
        self.hp_compressor.oil_contact.set_attr(pr1=1, pr2=1, ttd_u=0)
        self.hp_compressor.oil_in.set_attr(
            fluid={OIL: 1}, fluid_engines={OIL: IncompressibleFluidWrapper},
            fluid_wrapper_kwargs={OIL: OIL_DATA}, T=OIL_T, p=OIL_P,
            m=OIL_FLOW[self.number]["high"] / 60e3 * OIL_RHO
        )
        self.hp_oil_out.set_attr(T=OIL_T)
        self.hp_compressor.motor.set_attr(eta=ETA_MOTOR)

        # condenser states
        self.cond_in.set_attr(x=1)
        self.cond_out.set_attr(x=0)
        self.sc_out.set_attr(fluid={NH3: 1})


class HP18Plant(AmmoniaHeatPumpPlant):
    """Shared inputs and results of the HP-18 plants."""

    Q_SINK = 5000.0
    P_WATER = 5.0
    source_arrangement = "parallel"
    sink_heat_exchanger = HeatExchanger

    def _parameter_lookup(self):
        lookup = super()._parameter_lookup()
        lookup["T_m"] = {"get": self.intermediate_temperatures, "set": self.set_intermediate_temperatures}
        for unit in range(1, len(self.units) + 1):
            lookup[f"T_m {unit}"] = {
                "get": lambda unit=unit: self.intermediate_saturation_temperature(unit),
                "set": lambda value, unit=unit: self.set_intermediate_pressure(unit, p_sat(value)),
            }
        return lookup

    def _create_load_share(self):
        """Heat to the water from all sink side heat exchangers of unit 1
        (refrigerant and oil) equals its share of the total heat."""
        self.load_share_1 = UserDefinedEquation(
            "hp1 load share", load_share_func, load_share_dependents,
            conns=[c for _, c_in, c_out in self.hot_streams[1] for c in (c_in, c_out)],
            params={"Q": self.load_share[0] * self.Q_SINK * 1e3}, infer_composition=False
        )
        self.nw.add_ude(self.load_share_1)

    def set_load_shares(self, shares):
        self.load_share = tuple(shares)
        self.load_share_1.params["Q"] = shares[0] * self.Q_SINK * 1e3

    def intermediate_temperatures(self):
        return tuple(self.intermediate_saturation_temperature(unit) for unit in self.intermediate)

    def set_intermediate_temperatures(self, temperatures):
        """Intermediate saturation temperatures in degC per unit, None for
        the geometric mean of evaporation and condensation pressure."""
        for unit, T in zip(self.intermediate_pressure, temperatures):
            self.set_intermediate_pressure(unit, None if T is None else p_sat(T))

    # -- results --------------------------------------------------------------

    def compressors(self):
        return {key: stage.compressor for key, stage in self.compressor_stages.items()}

    def total_power(self):
        return sum(cp.P.val for cp in self.compressors().values())

    def cop(self):
        return self.Q_SINK / self.total_power()

    def result_tables(self):
        compressors = pd.DataFrame(
            [(unit, role, cp.P.val, cp.pr.val) for (unit, role), cp in self.compressors().items()],
            columns=["unit", "item", "W", "PR"]
        ).set_index(["unit", "item"]).sort_index()
        states = pd.DataFrame(
            [
                (unit, state, self.states[(unit, state)].T.val, self.states[(unit, state)].p.val)
                for unit in self.intermediate for state in ("lp_dis", "hp_dis", "cond_in", "sc_out")
            ],
            columns=["unit", "item", "T", "p"]
        ).set_index(["unit", "item"])
        rows = [
            (unit, name, -hx.Q.val, hx.ttd_l.val, hx.ttd_u.val)
            for (unit, name), hx in self.sink_side.items() if isinstance(hx, HeatExchanger)
        ]
        if (1, "dshhb") in self.sink_side:
            rows.append((1, "dshh_ab", -self.hp1.dshh.Q.val - self.hp1.dshhb.Q.val, nan, nan))
        heat_exchangers = pd.DataFrame(
            rows, columns=["unit", "item", "Q", "dT_in", "dT_out"]
        ).set_index(["unit", "item"])
        kpi = pd.DataFrame(
            [(0, "plant", self.cop())], columns=["unit", "item", "COP"]
        ).set_index(["unit", "item"])
        return {
            "compressor": compressors, "state": states,
            "heat_exchanger": heat_exchangers, "kpi": kpi,
        }


class HP18HEN1(HP18Plant):
    """HEN (1), Fig. 2: all heat exchangers in series on the water side."""

    units = ("B", "B")
    load_share = (SHARE_1, 1 - SHARE_1)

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
            self.e_grid, self.e_lp_compressor_1, self.e_hp_compressor_1, self.e_lp_compressor_2,
            self.e_hp_compressor_2,
        )

        self._create_load_share()
        self.set_specifications()

    def _create_water(self):
        """District heating water in series through all heat exchangers."""
        self.water_source = Source("sink inlet")
        self.water_sink = Sink("sink outlet")

        # district heating water in the order of Fig. 2
        self.w_in = Connection(self.water_source, "out1", self.hp1.sc, "in2", label="w_in")
        self.w_sc_1 = Connection(self.hp1.sc, "out2", self.hp2.sc, "in2", label="w_hp1_sc_hp2_sc")
        self.w_sc_2 = Connection(self.hp2.sc, "out2", self.hp1.dshl, "in2", label="w_hp2_sc_hp1_dshl")
        self.w_dshl_1 = Connection(self.hp1.dshl, "out2", self.hp2.dshl, "in2", label="w_hp1_dshl_hp2_dshl")
        self.w_dshl_2 = Connection(self.hp2.dshl, "out2", self.hp1.cond, "in2", label="w_hp2_dshl_hp1_cond")
        self.w_cond_1 = Connection(self.hp1.cond, "out2", self.hp1.dshh, "in2", label="w_hp1_cond_hp1_dshh")
        self.w_dshh_1 = Connection(self.hp1.dshh, "out2", self.hp1.ocl, "in2", label="w_hp1_dshh_hp1_ocl")
        self.w_ocl_1 = Connection(self.hp1.ocl, "out2", self.hp2.ocl, "in2", label="w_hp1_ocl_hp2_ocl")
        self.w_ocl_2 = Connection(self.hp2.ocl, "out2", self.hp1.och, "in2", label="w_hp2_ocl_hp1_och")
        self.w_och_1 = Connection(self.hp1.och, "out2", self.hp2.och, "in2", label="w_hp1_och_hp2_och")
        self.w_och_2 = Connection(self.hp2.och, "out2", self.hp2.cond, "in2", label="w_hp2_och_hp2_cond")
        self.w_cond_2 = Connection(self.hp2.cond, "out2", self.hp2.dshh, "in2", label="w_hp2_cond_hp2_dshh")
        self.w_out = Connection(self.hp2.dshh, "out2", self.water_sink, "in1", label="w_out")
        self.nw.add_conns(
            self.w_in, self.w_sc_1, self.w_sc_2, self.w_dshl_1, self.w_dshl_2, self.w_cond_1,
            self.w_dshh_1, self.w_ocl_1, self.w_ocl_2, self.w_och_1, self.w_och_2, self.w_cond_2,
            self.w_out,
        )

        # no water states with a load share specification
        self.unit_boundaries = {}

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
        # heat exchangers to the district heating water, unit 1
        self.hp1.dshl.set_attr(pr1=1, pr2=1, ttd_l=PINCH)
        self.hp1.dshh.set_attr(pr1=1, pr2=1)
        self.hp1.cond.set_attr(pr1=1, pr2=1, ttd_u=PINCH)
        self.hp1.sc.set_attr(pr1=1, pr2=1, ttd_l=PINCH)
        self.hp1.ocl.set_attr(pr1=1, pr2=1)
        self.hp1.och.set_attr(pr1=1, pr2=1)

        # heat exchangers to the district heating water, unit 2
        self.hp2.dshl.set_attr(pr1=1, pr2=1, ttd_l=PINCH)
        self.hp2.dshh.set_attr(pr1=1, pr2=1)
        self.hp2.cond.set_attr(pr1=1, pr2=1, ttd_u=PINCH)
        self.hp2.sc.set_attr(pr1=1, pr2=1, ttd_l=PINCH)
        self.hp2.ocl.set_attr(pr1=1, pr2=1)
        self.hp2.och.set_attr(pr1=1, pr2=1)

        # district heating water
        self.w_in.set_attr(p=self.P_WATER, fluid={WATER: 1})


class HP18HEN2(HP18Plant):
    """HEN (2), Fig. 6a: three groups of parallel heat exchangers with
    isothermal mixing between the condensers."""

    units = ("B", "B")
    load_share = (SHARE_1, 1 - SHARE_1)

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
            self.e_grid, self.e_lp_compressor_1, self.e_hp_compressor_1, self.e_lp_compressor_2,
            self.e_hp_compressor_2,
        )

        self._create_load_share()
        self.set_specifications()

    def _create_water(self):
        """District heating water: group 1 in parallel, COND of unit 1, then
        group 2 in parallel followed by COND and DSH,H of unit 2, with the
        high-stage oil coolers in parallel to these three."""
        self.water_source = Source("sink inlet")
        self.water_sink = Sink("sink outlet")
        self.water_split_1 = Splitter("water split 1", num_out=4)
        self.water_merge_1 = Merge("water merge 1", num_in=4)
        self.water_split_2 = Splitter("water split 2", num_out=5)
        self.water_merge_2 = Merge("water merge 2", num_in=3)
        self.water_merge_3 = Merge("water merge 3", num_in=3)

        # group 1: subcoolers and low-stage desuperheaters
        self.w_in = Connection(self.water_source, "out1", self.water_split_1, "in1", label="w_in")
        self.w_s1_sc_1 = Connection(self.water_split_1, "out1", self.hp1.sc, "in2", label="w_s1_hp1_sc")
        self.w_s1_sc_2 = Connection(self.water_split_1, "out2", self.hp2.sc, "in2", label="w_s1_hp2_sc")
        self.w_s1_dshl_1 = Connection(self.water_split_1, "out3", self.hp1.dshl, "in2", label="w_s1_hp1_dshl")
        self.w_s1_dshl_2 = Connection(self.water_split_1, "out4", self.hp2.dshl, "in2", label="w_s1_hp2_dshl")
        self.w_sc_1 = Connection(self.hp1.sc, "out2", self.water_merge_1, "in1", label="w_hp1_sc_m1")
        self.w_sc_2 = Connection(self.hp2.sc, "out2", self.water_merge_1, "in2", label="w_hp2_sc_m1")
        self.w_dshl_1 = Connection(self.hp1.dshl, "out2", self.water_merge_1, "in3", label="w_hp1_dshl_m1")
        self.w_dshl_2 = Connection(self.hp2.dshl, "out2", self.water_merge_1, "in4", label="w_hp2_dshl_m1")
        self.w_m1 = Connection(self.water_merge_1, "out1", self.hp1.cond, "in2", label="w_m1_hp1_cond")
        self.w_cond_1 = Connection(self.hp1.cond, "out2", self.water_split_2, "in1", label="w_hp1_cond_s2")
        self.nw.add_conns(
            self.w_in, self.w_s1_sc_1, self.w_s1_sc_2, self.w_s1_dshl_1, self.w_s1_dshl_2, self.w_sc_1,
            self.w_sc_2, self.w_dshl_1, self.w_dshl_2, self.w_m1, self.w_cond_1,
        )

        # group 2: low-stage oil coolers and DSH,H of unit 1
        self.w_s2_ocl_2 = Connection(self.water_split_2, "out1", self.hp2.ocl, "in2", label="w_s2_hp2_ocl")
        self.w_s2_ocl_1 = Connection(self.water_split_2, "out2", self.hp1.ocl, "in2", label="w_s2_hp1_ocl")
        self.w_s2_dshh_1 = Connection(self.water_split_2, "out3", self.hp1.dshh, "in2", label="w_s2_hp1_dshh")
        self.w_ocl_2 = Connection(self.hp2.ocl, "out2", self.water_merge_2, "in1", label="w_hp2_ocl_m2")
        self.w_ocl_1 = Connection(self.hp1.ocl, "out2", self.water_merge_2, "in2", label="w_hp1_ocl_m2")
        self.w_dshh_1 = Connection(self.hp1.dshh, "out2", self.water_merge_2, "in3", label="w_hp1_dshh_m2")
        self.w_m2 = Connection(self.water_merge_2, "out1", self.hp2.cond, "in2", label="w_m2_hp2_cond")
        self.w_cond_2 = Connection(self.hp2.cond, "out2", self.hp2.dshh, "in2", label="w_hp2_cond_hp2_dshh")
        self.nw.add_conns(
            self.w_s2_ocl_2, self.w_s2_ocl_1, self.w_s2_dshh_1, self.w_ocl_2, self.w_ocl_1, self.w_dshh_1,
            self.w_m2, self.w_cond_2,
        )

        # group 3: DSH,H of unit 2 and the high-stage oil coolers
        self.w_s2_och_2 = Connection(self.water_split_2, "out4", self.hp2.och, "in2", label="w_s2_hp2_och")
        self.w_s2_och_1 = Connection(self.water_split_2, "out5", self.hp1.och, "in2", label="w_s2_hp1_och")
        self.w_dshh_2 = Connection(self.hp2.dshh, "out2", self.water_merge_3, "in1", label="w_hp2_dshh_m3")
        self.w_och_2 = Connection(self.hp2.och, "out2", self.water_merge_3, "in2", label="w_hp2_och_m3")
        self.w_och_1 = Connection(self.hp1.och, "out2", self.water_merge_3, "in3", label="w_hp1_och_m3")
        self.w_out = Connection(self.water_merge_3, "out1", self.water_sink, "in1", label="w_out")
        self.nw.add_conns(
            self.w_s2_och_2, self.w_s2_och_1, self.w_dshh_2, self.w_och_2, self.w_och_1, self.w_out,
        )

        # no water states with a load share specification
        self.unit_boundaries = {}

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
        # a merge equalizes its inlet pressures: of the parallel branches of a group only the first has
        # a water side pressure ratio (pr2)

        # heat exchangers to the district heating water, unit 1
        self.hp1.dshl.set_attr(pr1=1, ttd_l=PINCH)
        self.hp1.dshh.set_attr(pr1=1)
        self.hp1.cond.set_attr(pr1=1, pr2=1, ttd_u=PINCH)
        self.hp1.sc.set_attr(pr1=1, pr2=1, ttd_l=PINCH)
        self.hp1.ocl.set_attr(pr1=1)
        self.hp1.och.set_attr(pr1=1)

        # heat exchangers to the district heating water, unit 2
        self.hp2.dshl.set_attr(pr1=1, ttd_l=PINCH)
        self.hp2.dshh.set_attr(pr1=1, pr2=1)
        self.hp2.cond.set_attr(pr1=1, pr2=1, ttd_u=PINCH)
        self.hp2.sc.set_attr(pr1=1, ttd_l=PINCH)
        self.hp2.ocl.set_attr(pr1=1, pr2=1)
        self.hp2.och.set_attr(pr1=1)

        # district heating water
        self.w_in.set_attr(p=self.P_WATER, fluid={WATER: 1})

        # isothermal mixing of the parallel branches of group 1, 2 and 3
        self.w_sc_2.set_attr(T=Ref(self.w_sc_1, 1, 0))
        self.w_dshl_1.set_attr(T=Ref(self.w_sc_1, 1, 0))
        self.w_dshl_2.set_attr(T=Ref(self.w_sc_1, 1, 0))
        self.w_ocl_1.set_attr(T=Ref(self.w_ocl_2, 1, 0))
        self.w_dshh_1.set_attr(T=Ref(self.w_ocl_2, 1, 0))
        self.w_och_2.set_attr(T=Ref(self.w_dshh_2, 1, 0))
        self.w_och_1.set_attr(T=Ref(self.w_dshh_2, 1, 0))


class HP18HEN3(HP18Plant):
    """HEN (3), Fig. 6b: main path SC,1 - CON,1 - DSH,H,1 A, mixed with SC,2,
    then CON,2 and the split into DSH,H,1 B and DSH,H,2; the low-stage
    desuperheaters and the oil coolers in parallel to the main path."""

    units = ("B", "B")
    load_share = (SHARE_1, 1 - SHARE_1)

    def _create_network(self):
        self.nw = self._network()

        # units
        self.hp1 = TwoStageUnitSplitDSHH(self.nw, 1, self.sink_heat_exchanger)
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
            self.e_grid, self.e_lp_compressor_1, self.e_hp_compressor_1, self.e_lp_compressor_2,
            self.e_hp_compressor_2,
        )

        self._create_load_share()
        self.set_specifications()

    def _create_water(self):
        """District heating water: the main path and six single heat
        exchangers in parallel to it, from the first split to the final
        merge."""
        self.water_source = Source("sink inlet")
        self.water_sink = Sink("sink outlet")
        self.water_split_1 = Splitter("water split 1", num_out=8)
        self.water_merge_1 = Merge("water merge 1", num_in=2)
        self.water_split_2 = Splitter("water split 2", num_out=2)
        self.water_merge_final = Merge("water merge final", num_in=8)

        # main path: SC, COND, DSH,H A of unit 1, mixed with SC of unit 2, COND of unit 2, DSH,H B and DSH,H
        self.w_in = Connection(self.water_source, "out1", self.water_split_1, "in1", label="w_in")
        self.w_s1_sc_1 = Connection(self.water_split_1, "out1", self.hp1.sc, "in2", label="w_s1_hp1_sc")
        self.w_sc_1 = Connection(self.hp1.sc, "out2", self.hp1.cond, "in2", label="w_hp1_sc_hp1_cond")
        self.w_cond_1 = Connection(self.hp1.cond, "out2", self.hp1.dshh, "in2", label="w_hp1_cond_hp1_dshh")
        self.w_s1_sc_2 = Connection(self.water_split_1, "out2", self.hp2.sc, "in2", label="w_s1_hp2_sc")
        self.w_dshh_1 = Connection(self.hp1.dshh, "out2", self.water_merge_1, "in1", label="w_hp1_dshh_m1")
        self.w_sc_2 = Connection(self.hp2.sc, "out2", self.water_merge_1, "in2", label="w_hp2_sc_m1")
        self.w_m1 = Connection(self.water_merge_1, "out1", self.hp2.cond, "in2", label="w_m1_hp2_cond")
        self.w_cond_2 = Connection(self.hp2.cond, "out2", self.water_split_2, "in1", label="w_hp2_cond_s2")
        self.w_s2_dshhb_1 = Connection(self.water_split_2, "out1", self.hp1.dshhb, "in2", label="w_s2_hp1_dshhb")
        self.w_s2_dshh_2 = Connection(self.water_split_2, "out2", self.hp2.dshh, "in2", label="w_s2_hp2_dshh")
        self.w_dshhb_1 = Connection(self.hp1.dshhb, "out2", self.water_merge_final, "in1", label="w_hp1_dshhb_mf")
        self.w_dshh_2 = Connection(self.hp2.dshh, "out2", self.water_merge_final, "in2", label="w_hp2_dshh_mf")
        self.nw.add_conns(
            self.w_in, self.w_s1_sc_1, self.w_sc_1, self.w_cond_1, self.w_s1_sc_2, self.w_dshh_1, self.w_sc_2,
            self.w_m1, self.w_cond_2, self.w_s2_dshhb_1, self.w_s2_dshh_2, self.w_dshhb_1, self.w_dshh_2,
        )

        # parallel to the main path: low-stage desuperheaters and oil coolers
        self.w_s1_dshl_1 = Connection(self.water_split_1, "out3", self.hp1.dshl, "in2", label="w_s1_hp1_dshl")
        self.w_s1_dshl_2 = Connection(self.water_split_1, "out4", self.hp2.dshl, "in2", label="w_s1_hp2_dshl")
        self.w_s1_ocl_2 = Connection(self.water_split_1, "out5", self.hp2.ocl, "in2", label="w_s1_hp2_ocl")
        self.w_s1_ocl_1 = Connection(self.water_split_1, "out6", self.hp1.ocl, "in2", label="w_s1_hp1_ocl")
        self.w_s1_och_1 = Connection(self.water_split_1, "out7", self.hp1.och, "in2", label="w_s1_hp1_och")
        self.w_s1_och_2 = Connection(self.water_split_1, "out8", self.hp2.och, "in2", label="w_s1_hp2_och")
        self.w_dshl_1 = Connection(self.hp1.dshl, "out2", self.water_merge_final, "in3", label="w_hp1_dshl_mf")
        self.w_dshl_2 = Connection(self.hp2.dshl, "out2", self.water_merge_final, "in4", label="w_hp2_dshl_mf")
        self.w_ocl_2 = Connection(self.hp2.ocl, "out2", self.water_merge_final, "in5", label="w_hp2_ocl_mf")
        self.w_ocl_1 = Connection(self.hp1.ocl, "out2", self.water_merge_final, "in6", label="w_hp1_ocl_mf")
        self.w_och_1 = Connection(self.hp1.och, "out2", self.water_merge_final, "in7", label="w_hp1_och_mf")
        self.w_och_2 = Connection(self.hp2.och, "out2", self.water_merge_final, "in8", label="w_hp2_och_mf")
        self.w_out = Connection(self.water_merge_final, "out1", self.water_sink, "in1", label="w_out")
        self.nw.add_conns(
            self.w_s1_dshl_1, self.w_s1_dshl_2, self.w_s1_ocl_2, self.w_s1_ocl_1, self.w_s1_och_1,
            self.w_s1_och_2, self.w_dshl_1, self.w_dshl_2, self.w_ocl_2, self.w_ocl_1, self.w_och_1,
            self.w_och_2, self.w_out,
        )

        # no water states with a load share specification
        self.unit_boundaries = {}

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
        # a merge equalizes its inlet pressures: of its parallel branches only the first has a water
        # side pressure ratio (pr2)

        # heat exchangers to the district heating water, unit 1: pinch of DSH,H B at its refrigerant outlet
        self.hp1.dshl.set_attr(pr1=1, ttd_l=PINCH)
        self.hp1.dshhb.set_attr(pr1=1, pr2=1, ttd_l=PINCH)
        self.hp1.dshh.set_attr(pr1=1, pr2=1)
        self.hp1.cond.set_attr(pr1=1, pr2=1, ttd_u=PINCH)
        self.hp1.sc.set_attr(pr1=1, pr2=1, ttd_l=PINCH)
        self.hp1.ocl.set_attr(pr1=1)
        self.hp1.och.set_attr(pr1=1)

        # heat exchangers to the district heating water, unit 2: second pinch of SC at its hot end
        self.hp2.dshl.set_attr(pr1=1, ttd_l=PINCH)
        self.hp2.dshh.set_attr(pr1=1)
        self.hp2.cond.set_attr(pr1=1, pr2=1, ttd_u=PINCH)
        self.hp2.sc.set_attr(pr1=1, ttd_l=PINCH, ttd_u=PINCH)
        self.hp2.ocl.set_attr(pr1=1)
        self.hp2.och.set_attr(pr1=1)

        # district heating water
        self.w_in.set_attr(p=self.P_WATER, fluid={WATER: 1})

        # isothermal mixing at the final merge
        self.w_dshh_2.set_attr(T=Ref(self.w_dshhb_1, 1, 0))
        self.w_dshl_1.set_attr(T=Ref(self.w_dshhb_1, 1, 0))
        self.w_dshl_2.set_attr(T=Ref(self.w_dshhb_1, 1, 0))
        self.w_ocl_2.set_attr(T=Ref(self.w_dshhb_1, 1, 0))
        self.w_ocl_1.set_attr(T=Ref(self.w_dshhb_1, 1, 0))
        self.w_och_1.set_attr(T=Ref(self.w_dshhb_1, 1, 0))
        self.w_och_2.set_attr(T=Ref(self.w_dshhb_1, 1, 0))

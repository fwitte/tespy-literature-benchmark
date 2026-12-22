"""Brayton pumped thermal energy storage with molten salt and pressurised
water storage after Guan et al. (2026).

Charging and discharging are two closed air cycles that never run at the
same time. They are coupled by the storages only: over one cycle the salt
and the water that the charging cycle moves between the tanks are moved
back by the discharging cycle, at the same temperatures. With equal
charging and discharging time (8 h each) the storage mass flows of both
processes are equal, so one network holds both cycles and each storage
medium is one loop through its two heat exchangers. The tanks are the
connections of the loops.

Topology of Fig. 2 of the paper, with its state numbers:

- charging cycle: compressor 1 (1 - 2), HEX 1 to the salt (2 - 3), expander
  1 (3 - 4), HEX 2 from the water (4 - 1).
- discharging cycle: compressor 2 (5 - 6), intercooler HEX 3 (6 - 7),
  compressor 3 (7 - 8), HEX 4 from the salt (8 - 9), expander 2 (9 - 10),
  HEX 5 to the water (10 - 11), cooler HEX 6 (11 - 5).
- salt loop: hot tank, HEX 4, cold tank, HEX 1.
- water loop: cold tank, HEX 5, hot tank, HEX 2.
- electricity: the expander of a cycle and the grid drive its compressors
  (charging), the expander drives both compressors and feeds the grid
  (discharging).

Specifications:

- pressure ratio and isentropic efficiency of the three compressors,
  isentropic efficiency of both expanders,
- pressure ratio of the air side of all heat exchangers, no pressure loss
  on the storage side,
- air: pressure at the inlet of compressor 1 and of compressor 2, ambient
  temperature at the inlet of compressor 2, temperature behind the
  intercooler from the intercooling coefficient,
- minimum temperature difference at the cold end of HEX 1, at both ends of
  HEX 2 and at the hot end of HEX 4 and HEX 5,
- salt: temperature and pressure of the hot tank, temperature of the cold
  tank at its low limit (or the minimum temperature difference at the cold
  end of HEX 4, see :py:meth:`DualStoragePTES.set_case`),
- water: pressure of the hot tank from its saturation pressure with a
  margin (user defined equation),
- net electricity of discharging.
"""
import numpy as np
import pandas as pd

from tespy.components import Compressor
from tespy.components import CycleCloser
from tespy.components import HeatExchanger
from tespy.components import PowerBus
from tespy.components import PowerSink
from tespy.components import PowerSource
from tespy.components import SectionedHeatExchanger
from tespy.components import SimpleHeatExchanger
from tespy.components import Turbine
from tespy.connections import Connection
from tespy.connections import PowerConnection
from tespy.connections import Ref
from tespy.models.template import ModelTemplate
from tespy.networks import Network
from tespy.tools import UserDefinedEquation
from tespy.tools.fluid_properties import IncompressibleFluidWrapper

from reference_ptes import CASES
from reference_ptes import COMMON

# Solar Salt (60 % NaNO3, 40 % KNO3) after Zavoico (2001), SAND2001-2100,
# Sect. 1.6.3. The correlations are stated for 300 to 600 degC, the cold
# tank at 260 degC is an extrapolation. The paper names Fernandez et al.
# (2014) for its salt properties and does not print the values.
_T_SALT = np.linspace(260, 600, 18)
SOLAR_SALT = {
    "temperature_data": _T_SALT + 273.15,
    "density_data": 2090 - 0.636 * _T_SALT,
    "heat_capacity_data": 1443 + 0.172 * _T_SALT,
    "viscosity_data": (
        22.714 - 0.120 * _T_SALT + 2.281e-4 * _T_SALT ** 2 - 1.474e-7 * _T_SALT ** 3
    ) * 1e-3,
    "conductivity_data": 0.443 + 1.9e-4 * _T_SALT,
}


def saturation_margin_func(ude):
    """Storage pressure of the water: saturation pressure at the hot tank
    temperature times a margin."""
    hot_tank = ude.conns[0]
    return hot_tank.p.val_SI - ude.params["margin"] * hot_tank.fluid.wrapper["water"].p_sat(hot_tank.calc_T())


def saturation_margin_dependents(ude):
    hot_tank = ude.conns[0]
    return [hot_tank.p, hot_tank.h]


class DualStoragePTES(ModelTemplate):
    """Charging cycle (compressor 1, HEX 1, expander 1, HEX 2), discharging
    cycle (compressor 2, HEX 3, compressor 3, HEX 4, expander 2, HEX 5,
    HEX 6), salt loop (HEX 4, HEX 1) and water loop (HEX 5, HEX 2). The
    air states carry the numbers of Fig. 2 of the paper."""

    def _parameter_lookup(self):
        return {}

    def _create_network(self):
        self.nw = Network(iterinfo=False)
        self.nw.units.set_defaults(
            temperature="K", pressure="bar", enthalpy="kJ/kg", power="kW", heat="kW"
        )

        # components
        self.charge_closer = CycleCloser("charge cycle closer")
        self.compressor_1 = Compressor("compressor 1")
        self.hex_1 = HeatExchanger("HEX 1")
        self.expander_1 = Turbine("expander 1")
        self.hex_2 = SectionedHeatExchanger("HEX 2", num_sections=10)
        self.discharge_closer = CycleCloser("discharge cycle closer")
        self.compressor_2 = Compressor("compressor 2")
        self.hex_3 = SimpleHeatExchanger("HEX 3")
        self.compressor_3 = Compressor("compressor 3")
        self.hex_4 = HeatExchanger("HEX 4")
        self.expander_2 = Turbine("expander 2")
        self.hex_5 = SectionedHeatExchanger("HEX 5", num_sections=10)
        self.hex_6 = SimpleHeatExchanger("HEX 6")
        self.salt_closer = CycleCloser("salt hot tank")
        self.water_closer = CycleCloser("water cold tank")
        self.grid_supply = PowerSource("electricity input")
        self.charge_shaft = PowerBus("charge shaft", num_in=2, num_out=1)
        self.grid_feed = PowerSink("electricity output")
        self.discharge_shaft = PowerBus("discharge shaft", num_in=1, num_out=3)

        # charging cycle, state numbers of Fig. 2
        self.state_1 = Connection(self.charge_closer, "out1", self.compressor_1, "in1", label="1")
        self.state_2 = Connection(self.compressor_1, "out1", self.hex_1, "in1", label="2")
        self.state_3 = Connection(self.hex_1, "out1", self.expander_1, "in1", label="3")
        self.state_4 = Connection(self.expander_1, "out1", self.hex_2, "in2", label="4")
        self.state_1_return = Connection(self.hex_2, "out2", self.charge_closer, "in1", label="1 return")
        self.nw.add_conns(self.state_1, self.state_2, self.state_3, self.state_4, self.state_1_return)

        # discharging cycle, state numbers of Fig. 2
        self.state_5 = Connection(self.discharge_closer, "out1", self.compressor_2, "in1", label="5")
        self.state_6 = Connection(self.compressor_2, "out1", self.hex_3, "in1", label="6")
        self.state_7 = Connection(self.hex_3, "out1", self.compressor_3, "in1", label="7")
        self.state_8 = Connection(self.compressor_3, "out1", self.hex_4, "in2", label="8")
        self.state_9 = Connection(self.hex_4, "out2", self.expander_2, "in1", label="9")
        self.state_10 = Connection(self.expander_2, "out1", self.hex_5, "in1", label="10")
        self.state_11 = Connection(self.hex_5, "out1", self.hex_6, "in1", label="11")
        self.state_5_return = Connection(self.hex_6, "out1", self.discharge_closer, "in1", label="5 return")
        self.nw.add_conns(
            self.state_5, self.state_6, self.state_7, self.state_8, self.state_9, self.state_10,
            self.state_11, self.state_5_return,
        )

        # salt loop: hot tank, HEX 4, cold tank, HEX 1
        self.salt_hot = Connection(self.salt_closer, "out1", self.hex_4, "in1", label="salt_hot")
        self.salt_cold = Connection(self.hex_4, "out1", self.hex_1, "in2", label="salt_cold")
        self.salt_hot_return = Connection(self.hex_1, "out2", self.salt_closer, "in1", label="salt_hot return")
        self.nw.add_conns(self.salt_hot, self.salt_cold, self.salt_hot_return)

        # water loop: cold tank, HEX 5, hot tank, HEX 2
        self.water_cold = Connection(self.water_closer, "out1", self.hex_5, "in2", label="water_cold")
        self.water_hot = Connection(self.hex_5, "out2", self.hex_2, "in1", label="water_hot")
        self.water_cold_return = Connection(self.hex_2, "out1", self.water_closer, "in1", label="water_cold return")
        self.nw.add_conns(self.water_cold, self.water_hot, self.water_cold_return)

        # electricity: the expanders drive the compressors of their cycle
        self.e_charge = PowerConnection(self.grid_supply, "power", self.charge_shaft, "power_in1", label="e_charge")
        self.e_expander_1 = PowerConnection(
            self.expander_1, "power", self.charge_shaft, "power_in2", label="e_expander 1",
        )
        self.e_compressor_1 = PowerConnection(
            self.charge_shaft, "power_out1", self.compressor_1, "power", label="e_compressor 1",
        )
        self.e_expander_2 = PowerConnection(
            self.expander_2, "power", self.discharge_shaft, "power_in1", label="e_expander 2",
        )
        self.e_compressor_2 = PowerConnection(
            self.discharge_shaft, "power_out1", self.compressor_2, "power", label="e_compressor 2",
        )
        self.e_compressor_3 = PowerConnection(
            self.discharge_shaft, "power_out2", self.compressor_3, "power", label="e_compressor 3",
        )
        self.e_discharge = PowerConnection(
            self.discharge_shaft, "power_out3", self.grid_feed, "power", label="e_discharge",
        )
        self.nw.add_conns(
            self.e_charge, self.e_expander_1, self.e_compressor_1,
            self.e_expander_2, self.e_compressor_2, self.e_compressor_3, self.e_discharge,
        )

        self.set_specifications()

    def set_specifications(self):
        """Inputs of Table 3 and the minimum temperature differences of the
        heat exchangers. The pressure ratios of the compressors, the
        intercooling coefficient and the upper temperature difference of
        HEX 2 of an operating point follow in :py:meth:`set_case`."""
        td = COMMON["td_min"]
        air = {"Air": 1}

        # machines, the pressure ratios of the compressors are set per case
        self.compressor_1.set_attr(eta_s=COMMON["eta_compressor"])
        self.compressor_2.set_attr(eta_s=COMMON["eta_compressor"])
        self.compressor_3.set_attr(eta_s=COMMON["eta_compressor"])
        self.expander_1.set_attr(eta_s=COMMON["eta_expander"])
        self.expander_2.set_attr(eta_s=COMMON["eta_expander"])

        # heat exchangers: pressure ratio on the air side, minimum
        # temperature differences. The tanks of a medium share one pressure
        # and the loop is closed without a pump, so only one of its two heat
        # exchangers gets a pressure ratio on the storage side (HEX 4 for
        # the salt, HEX 5 for the water). The cold end of HEX 4 is specified
        # in set_case.
        self.hex_1.set_attr(pr1=COMMON["pr"], ttd_l=td)
        self.hex_2.set_attr(pr2=COMMON["pr"], ttd_l=td, ttd_u=td)
        self.hex_3.set_attr(pr=COMMON["pr"])
        self.hex_4.set_attr(pr1=1, pr2=COMMON["pr"], ttd_u=td)
        self.hex_5.set_attr(pr1=COMMON["pr"], pr2=1, ttd_u=td)
        self.hex_6.set_attr(pr=COMMON["pr"])

        # air of the charging cycle
        self.state_1.set_attr(fluid=air, p=COMMON["p_min"])

        # air of the discharging cycle: ambient compressor inlet
        self.state_5.set_attr(fluid=air, p=COMMON["p_min"], T=COMMON["T_ambient"])

        # salt
        self.salt_hot.set_attr(
            fluid={"salt": 1}, fluid_engines={"salt": IncompressibleFluidWrapper},
            fluid_wrapper_kwargs={"salt": SOLAR_SALT},
            T=COMMON["T_salt_hot"], p=COMMON["p_salt"],
        )

        # water, its pressure follows from the saturation pressure in the
        # hot tank
        self.water_hot.set_attr(fluid={"water": 1})
        self.water_pressure = UserDefinedEquation(
            "water storage pressure", saturation_margin_func, saturation_margin_dependents,
            conns=[self.water_hot], params={"margin": COMMON["p_water_margin"]}
        )
        self.nw.add_ude(self.water_pressure)

        # electricity
        self.e_discharge.set_attr(E=COMMON["P_discharge"])

    def set_case(self, name):
        """Pressure ratios and intercooling coefficient of an operating
        point of Tables 4 and 8."""
        case = CASES.loc[name]
        self.compressor_1.set_attr(pr=case["beta_ch"])
        self.compressor_2.set_attr(pr=case["beta_d1"])
        self.compressor_3.set_attr(pr=case["beta_d2"])
        self.hex_2.set_attr(ttd_u=case["td_hex_2"])
        # intercooling coefficient alpha: 0 cools the air back to the inlet
        # temperature of compressor 2, 1 is no intercooling
        alpha = case["alpha"]
        self.state_7.set_attr(T=Ref(self.state_6, alpha, (1 - alpha) * COMMON["T_ambient"]))
        # calculation workflow of the paper (Fig. 3): the cold tank is at the
        # low temperature limit of the salt unless compressor 3 delivers
        # hotter air, then it follows the air at the inlet of HEX 4
        if case["salt_limit"]:
            self.salt_cold.set_attr(T=COMMON["T_salt_cold_min"])
        else:
            self.hex_4.set_attr(ttd_l=COMMON["td_min"])

    # -- results --------------------------------------------------------------

    def round_trip_efficiency(self):
        """Net electricity of discharging over net electricity of charging
        in %."""
        return self.e_discharge.E.val_SI / self.e_charge.E.val_SI * 100

    def results(self, name):
        """Results in the format of the reference (index table, case, item,
        quantity)."""
        rows = [
            ("states", "2", "T", self.state_2.T.val_SI),
            ("states", "4", "T", self.state_4.T.val_SI),
            ("states", "6", "T", self.state_6.T.val_SI),
            ("states", "8", "T", self.state_8.T.val_SI),
            ("states", "10", "T", self.state_10.T.val_SI),
            ("states", "11", "T", self.state_11.T.val_SI),
            ("states", "water hot", "p", self.water_hot.p.val_SI / 1e5),
            ("heat", "HEX1", "Q", -self.hex_1.Q.val_SI / 1e6),
            ("heat", "HEX2", "Q", -self.hex_2.Q.val_SI / 1e6),
            ("heat", "HEX3", "Q", -self.hex_3.Q.val_SI / 1e6),
            ("heat", "HEX6", "Q", -self.hex_6.Q.val_SI / 1e6),
            ("power", "EXP1", "power", self.e_expander_1.E.val_SI / 1e3),
            ("power", "COM2", "power", self.e_compressor_2.E.val_SI / 1e3),
            ("power", "COM3", "power", self.e_compressor_3.E.val_SI / 1e3),
            ("performance", "system", "RTE", self.round_trip_efficiency()),
        ]
        table = pd.DataFrame(rows, columns=["table", "item", "quantity", "value"])
        table["case"] = name
        return table.set_index(["table", "case", "item", "quantity"])["value"]


def create(name):
    """Model of an operating point of the reference."""
    model = DualStoragePTES()
    model.set_case(name)
    return model

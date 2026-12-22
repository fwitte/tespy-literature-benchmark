"""Double flash CHP geothermal power plant Hellisheidi after Manfrida et al.
(2023), Geothermics 113, 102758, Fig. 2 and supplementary Table A4.

Topology with the stream numbers of Fig. 2:

- geothermal fluid: well (1), wellhead valve (2), HP steam separator, steam
  (3) through the HP turbines (4), DH condenser HP (4b) and condenser HP
  (5), pump 1 (16) to mixing point 1. The brine of the HP separator (6)
  passes the HP throttling valve (7) into the LP steam separator, its steam
  (8) the LP turbine (9), condenser LP (10) and pump 3 (22) to mixing
  point 2. The LP brine (11) heats the district heating water in the HE for
  DH (12) and is reinjected.
- district heating water: fresh water (13) through the DH condenser HP (14)
  and the HE for DH (15) to Reykjavik.
- HP cooling water: from the HP cooling tower (18) through the condenser HP
  (19), mixing point 1 with the condensate (17), pump 2 (25) back to the
  cooling tower. The blowdown (26) leaves the tower basin to reinjection,
  ambient air (28) takes up heat and evaporated water (29).
- LP cooling water: the same with the condenser LP (20, 21), mixing point 2
  (23), pump 4 (24), blowdown (27) and air (30, 31).

The cooling towers are :code:`WetCoolingTower` components with a splitter
for the blowdown behind them. The geothermal fluid is pure water, the tower
fans are not part of the net power.

Specifications:

- well: mass flow and pressure, saturated liquid,
- pressures of the separators and condensers (states 2, 4, 7, 9),
- isentropic efficiencies of the turbines and pumps, outlet pressure of
  the cooling water pumps,
- no pressure losses in the heat exchangers,
- district heating water: inlet mass flow, pressure and temperature,
  temperatures behind the DH condenser HP and the HE for DH,
- cooling water: pressure and temperature behind the towers, outlet
  temperature of the condensers,
- cooling towers: ambient air at 15 degC and 50 % relative humidity,
  saturated air outlet at 27.5 degC.
"""
import pandas as pd

from tespy.components import Condenser
from tespy.components import DropletSeparator
from tespy.components import HeatExchanger
from tespy.components import Merge
from tespy.components import Pump
from tespy.components import Sink
from tespy.components import Source
from tespy.components import Splitter
from tespy.components import Turbine
from tespy.components import Valve
from tespy.connections import Connection
from tespy.connections import HAConnection
from tespy.models import ModelTemplate
from tespy.networks import Network

from cooling_tower import WetCoolingTower

WATER = {"water": 1}


class Hellisheidi(ModelTemplate):
    """Hellisheidi with the parameters of Tables A4 and A6."""

    # well (state 1)
    m_well = 1148.0
    p_well = 158.81
    # separators and condensers
    p_hp_separator = 10.0
    p_lp_separator = 2.0
    p_hp_condenser = 0.1
    p_lp_condenser = 0.068
    # machines (Table A6)
    eta_hp_turbine = 0.7808
    eta_lp_turbine = 0.8805
    eta_pump = 0.9
    p_cooling_water_return = 1.993
    # district heating water
    m_dh = 387.4
    p_dh = 1.01
    T_dh_in = 5.0
    T_dh_condenser = 41.0
    T_dh_out = 87.0
    # cooling water
    p_cooling_water = 1.013
    T_cooling_water = 15.0
    T_hp_cooling_water_out = 33.98
    T_lp_cooling_water_out = 27.97
    # cooling towers: ambient air (state 28 and 30) and air outlet
    p_ambient = 1.013
    T_ambient = 15.0
    r_ambient = 0.5
    T_air_out = 27.5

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

        # components, numbers of Table 1
        self.well = Source("borehole")
        self.wellhead_valve = Valve("wellhead valve")
        self.hp_separator = DropletSeparator("HP steam separator")
        self.hp_turbine = Turbine("HP turbines")
        self.dh_condenser = HeatExchanger("DH condenser HP")
        self.hp_condenser = Condenser("condenser HP")
        self.pump_1 = Pump("pump 1")
        self.mixing_point_1 = Merge("mixing point 1")
        self.pump_2 = Pump("pump 2")
        self.hp_valve = Valve("HP throttling valve")
        self.lp_separator = DropletSeparator("LP steam separator")
        self.lp_turbine = Turbine("LP turbine")
        self.lp_condenser = Condenser("condenser LP")
        self.pump_3 = Pump("pump 3")
        self.mixing_point_2 = Merge("mixing point 2")
        self.pump_4 = Pump("pump 4")
        self.dh_heat_exchanger = HeatExchanger("HE for DH")
        self.reinjection = Sink("reinjection")
        self.fresh_water = Source("fresh water")
        self.district_heating = Sink("Reykjavik DH")
        self.hp_tower = WetCoolingTower("HP cooling tower")
        self.hp_basin = Splitter("HP tower basin")
        self.hp_blowdown = Sink("HP blowdown reinjection")
        self.hp_air_in = Source("HP tower air inlet")
        self.hp_air_out = Sink("HP tower air outlet")
        self.lp_tower = WetCoolingTower("LP cooling tower")
        self.lp_basin = Splitter("LP tower basin")
        self.lp_blowdown = Sink("LP blowdown reinjection")
        self.lp_air_in = Source("LP tower air inlet")
        self.lp_air_out = Sink("LP tower air outlet")

        # geothermal fluid, HP part
        self.c1 = Connection(self.well, "out1", self.wellhead_valve, "in1", label="1")
        self.c2 = Connection(self.wellhead_valve, "out1", self.hp_separator, "in1", label="2")
        self.c3 = Connection(self.hp_separator, "out2", self.hp_turbine, "in1", label="3")
        self.c4 = Connection(self.hp_turbine, "out1", self.dh_condenser, "in1", label="4")
        self.c4b = Connection(self.dh_condenser, "out1", self.hp_condenser, "in1", label="4b")
        self.c5 = Connection(self.hp_condenser, "out1", self.pump_1, "in1", label="5")
        self.c16 = Connection(self.pump_1, "out1", self.mixing_point_1, "in1", label="16")
        self.nw.add_conns(self.c1, self.c2, self.c3, self.c4, self.c4b, self.c5, self.c16)

        # geothermal fluid, LP part and brine
        self.c6 = Connection(self.hp_separator, "out1", self.hp_valve, "in1", label="6")
        self.c7 = Connection(self.hp_valve, "out1", self.lp_separator, "in1", label="7")
        self.c8 = Connection(self.lp_separator, "out2", self.lp_turbine, "in1", label="8")
        self.c9 = Connection(self.lp_turbine, "out1", self.lp_condenser, "in1", label="9")
        self.c10 = Connection(self.lp_condenser, "out1", self.pump_3, "in1", label="10")
        self.c22 = Connection(self.pump_3, "out1", self.mixing_point_2, "in1", label="22")
        self.c11 = Connection(self.lp_separator, "out1", self.dh_heat_exchanger, "in1", label="11")
        self.c12 = Connection(self.dh_heat_exchanger, "out1", self.reinjection, "in1", label="12")
        self.nw.add_conns(self.c6, self.c7, self.c8, self.c9, self.c10, self.c22, self.c11, self.c12)

        # district heating water
        self.c13 = Connection(self.fresh_water, "out1", self.dh_condenser, "in2", label="13")
        self.c14 = Connection(self.dh_condenser, "out2", self.dh_heat_exchanger, "in2", label="14")
        self.c15 = Connection(self.dh_heat_exchanger, "out2", self.district_heating, "in1", label="15")
        self.nw.add_conns(self.c13, self.c14, self.c15)

        # HP cooling water and air
        self.c18 = Connection(self.hp_basin, "out1", self.hp_condenser, "in2", label="18")
        self.c19 = Connection(self.hp_condenser, "out2", self.mixing_point_1, "in2", label="19")
        self.c17 = Connection(self.mixing_point_1, "out1", self.pump_2, "in1", label="17")
        self.c25 = Connection(self.pump_2, "out1", self.hp_tower, "in1", label="25")
        self.c25b = Connection(self.hp_tower, "out1", self.hp_basin, "in1", label="25b")
        self.c26 = Connection(self.hp_basin, "out2", self.hp_blowdown, "in1", label="26")
        self.c28 = HAConnection(self.hp_air_in, "out1", self.hp_tower, "in2", label="28")
        self.c29 = HAConnection(self.hp_tower, "out2", self.hp_air_out, "in1", label="29")
        self.nw.add_conns(self.c18, self.c19, self.c17, self.c25, self.c25b, self.c26, self.c28, self.c29)

        # LP cooling water and air
        self.c20 = Connection(self.lp_basin, "out1", self.lp_condenser, "in2", label="20")
        self.c21 = Connection(self.lp_condenser, "out2", self.mixing_point_2, "in2", label="21")
        self.c23 = Connection(self.mixing_point_2, "out1", self.pump_4, "in1", label="23")
        self.c24 = Connection(self.pump_4, "out1", self.lp_tower, "in1", label="24")
        self.c24b = Connection(self.lp_tower, "out1", self.lp_basin, "in1", label="24b")
        self.c27 = Connection(self.lp_basin, "out2", self.lp_blowdown, "in1", label="27")
        self.c30 = HAConnection(self.lp_air_in, "out1", self.lp_tower, "in2", label="30")
        self.c31 = HAConnection(self.lp_tower, "out2", self.lp_air_out, "in1", label="31")
        self.nw.add_conns(self.c20, self.c21, self.c23, self.c24, self.c24b, self.c27, self.c30, self.c31)

        self.set_specifications()

    def set_specifications(self):
        # machines
        self.hp_turbine.set_attr(eta_s=self.eta_hp_turbine)
        self.lp_turbine.set_attr(eta_s=self.eta_lp_turbine)
        self.pump_1.set_attr(eta_s=self.eta_pump)
        self.pump_2.set_attr(eta_s=self.eta_pump)
        self.pump_3.set_attr(eta_s=self.eta_pump)
        self.pump_4.set_attr(eta_s=self.eta_pump)

        # heat exchangers: no pressure losses
        self.dh_condenser.set_attr(pr1=1, pr2=1)
        self.hp_condenser.set_attr(pr1=1, pr2=1)
        self.lp_condenser.set_attr(pr1=1, pr2=1)
        self.dh_heat_exchanger.set_attr(pr1=1, pr2=1)

        # geothermal fluid
        self.c1.set_attr(fluid=WATER, m=self.m_well, p=self.p_well, x=0)
        self.c2.set_attr(p=self.p_hp_separator)
        self.c4.set_attr(p=self.p_hp_condenser)
        self.c7.set_attr(p=self.p_lp_separator)
        self.c9.set_attr(p=self.p_lp_condenser)
        # the outlet pressures of pump 1 (16) and pump 3 (22) follow from the mixing points

        # district heating water
        self.c13.set_attr(fluid=WATER, m=self.m_dh, p=self.p_dh, T=self.T_dh_in)
        self.c14.set_attr(T=self.T_dh_condenser)
        self.c15.set_attr(T=self.T_dh_out)

        # cooling water
        self.c18.set_attr(p=self.p_cooling_water, T=self.T_cooling_water)
        self.c19.set_attr(T=self.T_hp_cooling_water_out)
        self.c25.set_attr(p=self.p_cooling_water_return)
        self.c20.set_attr(p=self.p_cooling_water, T=self.T_cooling_water)
        self.c21.set_attr(T=self.T_lp_cooling_water_out)
        self.c24.set_attr(p=self.p_cooling_water_return)

        # cooling tower air
        self.c28.set_attr(p=self.p_ambient, T=self.T_ambient, r=self.r_ambient, fluid_balance=True)
        self.c29.set_attr(T=self.T_air_out, r=1, fluid_balance=True)
        self.c30.set_attr(p=self.p_ambient, T=self.T_ambient, r=self.r_ambient, fluid_balance=True)
        self.c31.set_attr(T=self.T_air_out, r=1, fluid_balance=True)
        # the air composition follows from the relative humidity, TESPy cannot start without a guess
        self.c28.set_attr(fluid0={"air": 0.99, "water": 0.01})
        self.c30.set_attr(fluid0={"air": 0.99, "water": 0.01})

    # -- results --------------------------------------------------------------

    def state_table(self):
        """Mass flow (dry air for the air streams), pressure, temperature and
        vapour quality of the streams of Fig. 2."""
        rows = {}
        for c in self.nw.conns["object"]:
            rows[c.label] = {"m": c.m.val, "p": c.p.val, "T": c.T.val}
            if not isinstance(c, HAConnection):
                rows[c.label]["x"] = c.x.val
        return pd.DataFrame(rows).T

    def performance(self):
        """Powers and heat flows of Table A6 in kW. The paper lists the heat of
        the DH condenser HP and the condenser HP as one value."""
        W_hp = -self.hp_turbine.P.val
        W_lp = -self.lp_turbine.P.val
        pumps = {
            "pump 1": self.pump_1.P.val, "pump 2": self.pump_2.P.val,
            "pump 3": self.pump_3.P.val, "pump 4": self.pump_4.P.val,
        }
        Q_dh_condenser = -self.dh_condenser.Q.val
        Q_he = -self.dh_heat_exchanger.Q.val
        return {
            ("HP turbines", "W"): W_hp,
            ("LP turbine", "W"): W_lp,
            **{(label, "W"): value for label, value in pumps.items()},
            ("DH condenser HP and condenser HP", "Q"): Q_dh_condenser - self.hp_condenser.Q.val,
            ("condenser LP", "Q"): -self.lp_condenser.Q.val,
            ("HE for DH", "Q"): Q_he,
            ("district heating", "Q"): Q_dh_condenser + Q_he,
            ("plant", "W_net"): W_hp + W_lp - sum(pumps.values()),
        }

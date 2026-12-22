"""Combined cycle gas turbine with a three-pressure reheat heat recovery steam
generator (HRSG) and district heating of Zoder et al. (2018), Fig. 1 and
Fig. 5.

Topology, stream numbers of Fig. 1 and Fig. 5:

- Gas turbine: the block of gas_turbine.py (streams 1 to 14), the fuel is
  preheated in FPH (9 -> 10).
- Flue gas: expander outlet (14) through SH4, RH3, SH3, RH2, SH2, RH1, SH1,
  EVAP1, ECO3, SH5, ECO2, EVAP2, SH6, ECO4, ECO1, EVAP3 and CPH2 (15 to 30)
  to the stack (31).
- Condensate: condenser CON (32), cycle closer (32c), pump P1 (33), CPH1
  (34), mixed with the water from FPH (35), CPH2 (36), split into the LP
  feed water (55) and the feed water to P2 (37, 38), split into the HP feed
  water to P3 (39) and the IP feed water (50).
- High pressure: P3 (40), ECO1 (41), ECO2 (42), ECO3 (43), EVAP1 (44),
  SH1 to SH4 (45 to 48), ST1 (49).
- Intermediate pressure: ECO4 (51), split into EVAP2 (52) and the fuel
  preheater water (88), EVAP2 (53), SH5 (54), mixed with the ST1 outlet
  (59), reheated in RH1 to RH3 (60 to 62), ST2 (63).
- Low pressure: throttle TV3 (56), EVAP3 (57), SH6 (58), mixed with the ST2
  outlet (64, 65).
- Steam turbines: ST3 (65 -> 66), ST4 (67 -> 68), ST5 (69 -> 70) to the
  condenser (70m behind the mixer of the drain from CPH1).
- District heating: extractions behind ST2 (75), ST3 (79) and ST4 (83),
  throttled (TV4, TV6, TV8) into the heating condensers HC3, HC2 and HC1,
  condensate cascaded HC3 -> TV5 -> HC2 (80m) -> TV7 -> HC1 (84m) -> CPH1
  (85, 86) -> TV9 (87) to the condenser. Water side: return (71), HC1 (72),
  HC2 (73), HC3 (74) to the flow.
- Fuel preheating: IP water (88) through FPH (89) and TV10 (90) into the
  condensate line.
- Cooling water: P4 (91, 92) through CON (93).
- Power: GT and ST generators to the grid, the pump motors from the grid.

Extra labels: 32c behind the cycle closer, 70m, 80m and 84m behind the
mixers in front of CON, HC2 and HC1 (a TESPy condenser has one hot inlet).

Specifications of Table 1:

- gas turbine as in gas_turbine.py, 400 MW net, fuel preheated by 190 K,
- live steam 170 bar and 600 degC, reheat 34 bar and 600 degC, steam
  turbine inlets ST3 4.5 bar, ST4 2 bar, ST5 1 bar,
- steam turbines and pumps: isentropic efficiency 0.9, generators and
  motors 0.995,
- heat exchangers: 1 % water side and 0.2 % flue gas side pressure loss,
  evaporators 3 % and 0.3 %, 10 K minimum temperature difference, 15 K in
  the evaporators (pinch at their flue gas outlet),
- cooling water: inlet 8 degC, 6 K temperature rise.

Assumptions for inputs the paper does not give:

- saturated liquid behind ECO3, ECO4 and the throttle TV3 in front of EVAP3,
  saturated steam behind the evaporators (no drum), ECO1, ECO2, SH5 and SH6
  at 10 K upper, CPH1 and FPH at 10 K lower terminal temperature
  difference,
- temperatures between SH1 to SH4 420, 480 and 540 degC, between RH1 to RH3
  440 and 520 degC,
- condenser: 10 K upper terminal temperature difference, condensate pump
  outlet 10 bar, cooling water pump outlet 2 bar,
- district heating: 180 MW, return 65 degC at 10 bar, flow 130 degC, one
  third of the heat per heating condenser, 3 K upper terminal temperature
  difference, no steam side and 1 % water side pressure loss in the heating
  condensers and the condenser,
- fuel supply at 5 degC.
"""
from gas_turbine import FUEL
from gas_turbine import P0
from gas_turbine import T0
from gas_turbine import UNITS
from gas_turbine import GasTurbineBlock

from tespy.components import Condenser
from tespy.components import CycleCloser
from tespy.components import Generator
from tespy.components import HeatExchanger
from tespy.components import Merge
from tespy.components import Motor
from tespy.components import PowerBus
from tespy.components import PowerSink
from tespy.components import Pump
from tespy.components import Sink
from tespy.components import Source
from tespy.components import Splitter
from tespy.components import Turbine
from tespy.components import Valve
from tespy.connections import Connection
from tespy.connections import PowerConnection
from tespy.connections import Ref
from tespy.models import ModelTemplate
from tespy.networks import Network

WATER = {"water": 1}


class CCGT(ModelTemplate):
    """400 MW gas turbine, three-pressure reheat HRSG, three heating
    condensers."""

    district_heat = 180
    heating_condenser_shares = (1 / 3, 1 / 3, 1 / 3)

    def _parameter_lookup(self):
        return {}

    def _create_network(self):
        self.nw = Network(iterinfo=False)
        self.nw.units.set_defaults(**UNITS)

        # components: HRSG in the order of the flue gas path
        self.sh4 = HeatExchanger("SH4")
        self.rh3 = HeatExchanger("RH3")
        self.sh3 = HeatExchanger("SH3")
        self.rh2 = HeatExchanger("RH2")
        self.sh2 = HeatExchanger("SH2")
        self.rh1 = HeatExchanger("RH1")
        self.sh1 = HeatExchanger("SH1")
        self.evap1 = HeatExchanger("EVAP1")
        self.eco3 = HeatExchanger("ECO3")
        self.sh5 = HeatExchanger("SH5")
        self.eco2 = HeatExchanger("ECO2")
        self.evap2 = HeatExchanger("EVAP2")
        self.sh6 = HeatExchanger("SH6")
        self.eco4 = HeatExchanger("ECO4")
        self.eco1 = HeatExchanger("ECO1")
        self.evap3 = HeatExchanger("EVAP3")
        self.cph2 = HeatExchanger("CPH2")
        self.stack = Sink("stack")

        # components: fuel, condensate and feed water
        self.fuel_supply = Source("fuel")
        self.fph = HeatExchanger("FPH")
        self.cph1 = HeatExchanger("CPH1")
        self.condenser = Condenser("CON")
        self.cycle_closer = CycleCloser("cycle closer")
        self.p1 = Pump("P1")
        self.p2 = Pump("P2")
        self.p3 = Pump("P3")
        self.fph_mixer = Merge("FPH return mixer")
        self.lp_feed_splitter = Splitter("LP feed water splitter")
        self.hp_ip_splitter = Splitter("HP IP feed water splitter")
        self.fph_splitter = Splitter("FPH water splitter")
        self.tv3 = Valve("TV3")
        self.tv10 = Valve("TV10")

        # components: steam turbines and extractions
        self.st1 = Turbine("ST1")
        self.st2 = Turbine("ST2")
        self.st3 = Turbine("ST3")
        self.st4 = Turbine("ST4")
        self.st5 = Turbine("ST5")
        self.reheat_mixer = Merge("reheat mixer")
        self.lp_steam_mixer = Merge("LP steam mixer")
        self.extraction_st2 = Splitter("extraction ST2")
        self.extraction_st3 = Splitter("extraction ST3")
        self.extraction_st4 = Splitter("extraction ST4")
        self.condenser_mixer = Merge("CON inlet mixer")

        # components: district heating
        self.hc1 = Condenser("HC1")
        self.hc2 = Condenser("HC2")
        self.hc3 = Condenser("HC3")
        self.tv4 = Valve("TV4")
        self.tv5 = Valve("TV5")
        self.tv6 = Valve("TV6")
        self.tv7 = Valve("TV7")
        self.tv8 = Valve("TV8")
        self.tv9 = Valve("TV9")
        self.hc2_mixer = Merge("HC2 inlet mixer")
        self.hc1_mixer = Merge("HC1 inlet mixer")
        self.dh_return = Source("district heating return")
        self.dh_flow = Sink("district heating flow")

        # components: cooling water
        self.cooling_water_inlet = Source("cooling water inlet")
        self.cooling_water_outlet = Sink("cooling water outlet")
        self.p4 = Pump("P4")

        # components: power
        self.gt_generator = Generator("GT generator")
        self.st_shaft = PowerBus("ST shaft", num_in=5, num_out=1)
        self.st_generator = Generator("ST generator")
        self.electricity = PowerBus("electricity", num_in=2, num_out=5)
        self.motor_p1 = Motor("motor P1")
        self.motor_p2 = Motor("motor P2")
        self.motor_p3 = Motor("motor P3")
        self.motor_p4 = Motor("motor P4")
        self.grid = PowerSink("grid")

        # gas turbine, streams 1 to 14
        self.gas_turbine = GasTurbineBlock(self.nw, (self.fph, "out2"), (self.sh4, "in1"))

        # flue gas
        self.c15 = Connection(self.sh4, "out1", self.rh3, "in1", label="15")
        self.c16 = Connection(self.rh3, "out1", self.sh3, "in1", label="16")
        self.c17 = Connection(self.sh3, "out1", self.rh2, "in1", label="17")
        self.c18 = Connection(self.rh2, "out1", self.sh2, "in1", label="18")
        self.c19 = Connection(self.sh2, "out1", self.rh1, "in1", label="19")
        self.c20 = Connection(self.rh1, "out1", self.sh1, "in1", label="20")
        self.c21 = Connection(self.sh1, "out1", self.evap1, "in1", label="21")
        self.c22 = Connection(self.evap1, "out1", self.eco3, "in1", label="22")
        self.c23 = Connection(self.eco3, "out1", self.sh5, "in1", label="23")
        self.c24 = Connection(self.sh5, "out1", self.eco2, "in1", label="24")
        self.c25 = Connection(self.eco2, "out1", self.evap2, "in1", label="25")
        self.c26 = Connection(self.evap2, "out1", self.sh6, "in1", label="26")
        self.c27 = Connection(self.sh6, "out1", self.eco4, "in1", label="27")
        self.c28 = Connection(self.eco4, "out1", self.eco1, "in1", label="28")
        self.c29 = Connection(self.eco1, "out1", self.evap3, "in1", label="29")
        self.c30 = Connection(self.evap3, "out1", self.cph2, "in1", label="30")
        self.c31 = Connection(self.cph2, "out1", self.stack, "in1", label="31")
        self.nw.add_conns(
            self.c15, self.c16, self.c17, self.c18, self.c19, self.c20, self.c21, self.c22, self.c23,
            self.c24, self.c25, self.c26, self.c27, self.c28, self.c29, self.c30, self.c31,
        )

        # fuel
        self.c9 = Connection(self.fuel_supply, "out1", self.fph, "in2", label="9")
        self.nw.add_conns(self.c9)

        # condensate and feed water
        self.c32 = Connection(self.condenser, "out1", self.cycle_closer, "in1", label="32")
        self.c32c = Connection(self.cycle_closer, "out1", self.p1, "in1", label="32c")
        self.c33 = Connection(self.p1, "out1", self.cph1, "in2", label="33")
        self.c34 = Connection(self.cph1, "out2", self.fph_mixer, "in1", label="34")
        self.c35 = Connection(self.fph_mixer, "out1", self.cph2, "in2", label="35")
        self.c36 = Connection(self.cph2, "out2", self.lp_feed_splitter, "in1", label="36")
        self.c37 = Connection(self.lp_feed_splitter, "out1", self.p2, "in1", label="37")
        self.c38 = Connection(self.p2, "out1", self.hp_ip_splitter, "in1", label="38")
        self.c39 = Connection(self.hp_ip_splitter, "out1", self.p3, "in1", label="39")
        self.nw.add_conns(self.c32, self.c32c, self.c33, self.c34, self.c35, self.c36, self.c37, self.c38, self.c39)

        # high pressure
        self.c40 = Connection(self.p3, "out1", self.eco1, "in2", label="40")
        self.c41 = Connection(self.eco1, "out2", self.eco2, "in2", label="41")
        self.c42 = Connection(self.eco2, "out2", self.eco3, "in2", label="42")
        self.c43 = Connection(self.eco3, "out2", self.evap1, "in2", label="43")
        self.c44 = Connection(self.evap1, "out2", self.sh1, "in2", label="44")
        self.c45 = Connection(self.sh1, "out2", self.sh2, "in2", label="45")
        self.c46 = Connection(self.sh2, "out2", self.sh3, "in2", label="46")
        self.c47 = Connection(self.sh3, "out2", self.sh4, "in2", label="47")
        self.c48 = Connection(self.sh4, "out2", self.st1, "in1", label="48")
        self.c49 = Connection(self.st1, "out1", self.reheat_mixer, "in1", label="49")
        self.nw.add_conns(self.c40, self.c41, self.c42, self.c43, self.c44)
        self.nw.add_conns(self.c45, self.c46, self.c47, self.c48, self.c49)

        # intermediate pressure and reheat
        self.c50 = Connection(self.hp_ip_splitter, "out2", self.eco4, "in2", label="50")
        self.c51 = Connection(self.eco4, "out2", self.fph_splitter, "in1", label="51")
        self.c52 = Connection(self.fph_splitter, "out1", self.evap2, "in2", label="52")
        self.c53 = Connection(self.evap2, "out2", self.sh5, "in2", label="53")
        self.c54 = Connection(self.sh5, "out2", self.reheat_mixer, "in2", label="54")
        self.c59 = Connection(self.reheat_mixer, "out1", self.rh1, "in2", label="59")
        self.c60 = Connection(self.rh1, "out2", self.rh2, "in2", label="60")
        self.c61 = Connection(self.rh2, "out2", self.rh3, "in2", label="61")
        self.c62 = Connection(self.rh3, "out2", self.st2, "in1", label="62")
        self.nw.add_conns(self.c50, self.c51, self.c52, self.c53, self.c54, self.c59, self.c60, self.c61, self.c62)

        # low pressure
        self.c55 = Connection(self.lp_feed_splitter, "out2", self.tv3, "in1", label="55")
        self.c56 = Connection(self.tv3, "out1", self.evap3, "in2", label="56")
        self.c57 = Connection(self.evap3, "out2", self.sh6, "in2", label="57")
        self.c58 = Connection(self.sh6, "out2", self.lp_steam_mixer, "in2", label="58")
        self.nw.add_conns(self.c55, self.c56, self.c57, self.c58)

        # steam turbines with extractions
        self.c63 = Connection(self.st2, "out1", self.extraction_st2, "in1", label="63")
        self.c64 = Connection(self.extraction_st2, "out1", self.lp_steam_mixer, "in1", label="64")
        self.c65 = Connection(self.lp_steam_mixer, "out1", self.st3, "in1", label="65")
        self.c66 = Connection(self.st3, "out1", self.extraction_st3, "in1", label="66")
        self.c67 = Connection(self.extraction_st3, "out1", self.st4, "in1", label="67")
        self.c68 = Connection(self.st4, "out1", self.extraction_st4, "in1", label="68")
        self.c69 = Connection(self.extraction_st4, "out1", self.st5, "in1", label="69")
        self.c70 = Connection(self.st5, "out1", self.condenser_mixer, "in1", label="70")
        self.c70m = Connection(self.condenser_mixer, "out1", self.condenser, "in1", label="70m")
        self.nw.add_conns(self.c63, self.c64, self.c65, self.c66, self.c67, self.c68, self.c69, self.c70, self.c70m)

        # district heating, steam side with the condensate cascade
        self.c75 = Connection(self.extraction_st2, "out2", self.tv4, "in1", label="75")
        self.c76 = Connection(self.tv4, "out1", self.hc3, "in1", label="76")
        self.c77 = Connection(self.hc3, "out1", self.tv5, "in1", label="77")
        self.c78 = Connection(self.tv5, "out1", self.hc2_mixer, "in2", label="78")
        self.c79 = Connection(self.extraction_st3, "out2", self.tv6, "in1", label="79")
        self.c80 = Connection(self.tv6, "out1", self.hc2_mixer, "in1", label="80")
        self.c80m = Connection(self.hc2_mixer, "out1", self.hc2, "in1", label="80m")
        self.c81 = Connection(self.hc2, "out1", self.tv7, "in1", label="81")
        self.c82 = Connection(self.tv7, "out1", self.hc1_mixer, "in2", label="82")
        self.c83 = Connection(self.extraction_st4, "out2", self.tv8, "in1", label="83")
        self.c84 = Connection(self.tv8, "out1", self.hc1_mixer, "in1", label="84")
        self.c84m = Connection(self.hc1_mixer, "out1", self.hc1, "in1", label="84m")
        self.c85 = Connection(self.hc1, "out1", self.cph1, "in1", label="85")
        self.c86 = Connection(self.cph1, "out1", self.tv9, "in1", label="86")
        self.c87 = Connection(self.tv9, "out1", self.condenser_mixer, "in2", label="87")
        self.nw.add_conns(
            self.c75, self.c76, self.c77, self.c78, self.c79, self.c80, self.c80m, self.c81,
            self.c82, self.c83, self.c84, self.c84m, self.c85, self.c86, self.c87,
        )

        # district heating, water side
        self.c71 = Connection(self.dh_return, "out1", self.hc1, "in2", label="71")
        self.c72 = Connection(self.hc1, "out2", self.hc2, "in2", label="72")
        self.c73 = Connection(self.hc2, "out2", self.hc3, "in2", label="73")
        self.c74 = Connection(self.hc3, "out2", self.dh_flow, "in1", label="74")
        self.nw.add_conns(self.c71, self.c72, self.c73, self.c74)

        # fuel preheating with intermediate pressure water
        self.c88 = Connection(self.fph_splitter, "out2", self.fph, "in1", label="88")
        self.c89 = Connection(self.fph, "out1", self.tv10, "in1", label="89")
        self.c90 = Connection(self.tv10, "out1", self.fph_mixer, "in2", label="90")
        self.nw.add_conns(self.c88, self.c89, self.c90)

        # cooling water
        self.c91 = Connection(self.cooling_water_inlet, "out1", self.p4, "in1", label="91")
        self.c92 = Connection(self.p4, "out1", self.condenser, "in2", label="92")
        self.c93 = Connection(self.condenser, "out2", self.cooling_water_outlet, "in1", label="93")
        self.nw.add_conns(self.c91, self.c92, self.c93)

        # power
        self.e_gt_net = PowerConnection(
            self.gas_turbine.shaft, "power_out2", self.gt_generator, "power_in", label="e_gt_net"
        )
        self.e_gt_el = PowerConnection(self.gt_generator, "power_out", self.electricity, "power_in1", label="e_gt_el")
        self.e_st1 = PowerConnection(self.st1, "power", self.st_shaft, "power_in1", label="e_st1")
        self.e_st2 = PowerConnection(self.st2, "power", self.st_shaft, "power_in2", label="e_st2")
        self.e_st3 = PowerConnection(self.st3, "power", self.st_shaft, "power_in3", label="e_st3")
        self.e_st4 = PowerConnection(self.st4, "power", self.st_shaft, "power_in4", label="e_st4")
        self.e_st5 = PowerConnection(self.st5, "power", self.st_shaft, "power_in5", label="e_st5")
        self.e_st_net = PowerConnection(self.st_shaft, "power_out1", self.st_generator, "power_in", label="e_st_net")
        self.e_st_el = PowerConnection(self.st_generator, "power_out", self.electricity, "power_in2", label="e_st_el")
        self.e_motor_p1 = PowerConnection(self.electricity, "power_out1", self.motor_p1, "power_in", label="e_motor_p1")
        self.e_motor_p2 = PowerConnection(self.electricity, "power_out2", self.motor_p2, "power_in", label="e_motor_p2")
        self.e_motor_p3 = PowerConnection(self.electricity, "power_out3", self.motor_p3, "power_in", label="e_motor_p3")
        self.e_motor_p4 = PowerConnection(self.electricity, "power_out4", self.motor_p4, "power_in", label="e_motor_p4")
        self.e_p1 = PowerConnection(self.motor_p1, "power_out", self.p1, "power", label="e_p1")
        self.e_p2 = PowerConnection(self.motor_p2, "power_out", self.p2, "power", label="e_p2")
        self.e_p3 = PowerConnection(self.motor_p3, "power_out", self.p3, "power", label="e_p3")
        self.e_p4 = PowerConnection(self.motor_p4, "power_out", self.p4, "power", label="e_p4")
        self.e_net = PowerConnection(self.electricity, "power_out5", self.grid, "power", label="e_net")
        self.nw.add_conns(
            self.e_gt_net, self.e_gt_el, self.e_st1, self.e_st2, self.e_st3, self.e_st4, self.e_st5,
            self.e_st_net, self.e_st_el, self.e_motor_p1, self.e_motor_p2, self.e_motor_p3, self.e_motor_p4,
            self.e_p1, self.e_p2, self.e_p3, self.e_p4, self.e_net,
        )

        self.set_specifications()

    def set_specifications(self):
        # gas turbine, 400 MW net, fuel preheated by 190 K
        self.gas_turbine.set_specifications()
        self.e_gt_net.set_attr(E=400)
        self.c9.set_attr(fluid=FUEL, T=T0)
        self.gas_turbine.c10.set_attr(T=Ref(self.c9, 1, 190))
        self.c31.set_attr(p=P0)

        # machines
        self.st1.set_attr(eta_s=0.9)
        self.st2.set_attr(eta_s=0.9)
        self.st3.set_attr(eta_s=0.9)
        self.st4.set_attr(eta_s=0.9)
        self.st5.set_attr(eta_s=0.9)
        self.p1.set_attr(eta_s=0.9)
        self.p2.set_attr(eta_s=0.9)
        self.p3.set_attr(eta_s=0.9)
        self.p4.set_attr(eta_s=0.9)
        self.gt_generator.set_attr(eta=0.995)
        self.st_generator.set_attr(eta=0.995)
        self.motor_p1.set_attr(eta=0.995)
        self.motor_p2.set_attr(eta=0.995)
        self.motor_p3.set_attr(eta=0.995)
        self.motor_p4.set_attr(eta=0.995)

        # heat exchangers of the HRSG: pressure losses of Table 1
        self.sh4.set_attr(pr1=0.998, pr2=0.99)
        self.rh3.set_attr(pr1=0.998, pr2=0.99)
        self.sh3.set_attr(pr1=0.998, pr2=0.99)
        self.rh2.set_attr(pr1=0.998, pr2=0.99)
        self.sh2.set_attr(pr1=0.998, pr2=0.99)
        self.rh1.set_attr(pr1=0.998, pr2=0.99)
        self.sh1.set_attr(pr1=0.998, pr2=0.99)
        self.evap1.set_attr(pr1=0.997, pr2=0.97, ttd_l=15)
        self.eco3.set_attr(pr1=0.998, pr2=0.99)
        self.sh5.set_attr(pr1=0.998, pr2=0.99, ttd_u=10)
        self.eco2.set_attr(pr1=0.998, pr2=0.99, ttd_u=10)
        self.evap2.set_attr(pr1=0.997, pr2=0.97, ttd_l=15)
        self.sh6.set_attr(pr1=0.998, pr2=0.99, ttd_u=10)
        self.eco4.set_attr(pr1=0.998, pr2=0.99)
        self.eco1.set_attr(pr1=0.998, pr2=0.99, ttd_u=10)
        self.evap3.set_attr(pr1=0.997, pr2=0.97, ttd_l=15)
        self.cph2.set_attr(pr1=0.998, pr2=0.99)

        # other heat exchangers
        self.cph1.set_attr(pr1=0.99, pr2=0.99, ttd_l=10)
        self.fph.set_attr(pr1=0.99, pr2=0.99, ttd_l=10)
        self.condenser.set_attr(pr1=1, pr2=0.99, ttd_u=10)
        self.hc1.set_attr(pr1=1, pr2=0.99, ttd_u=3, Q=-self.district_heat * self.heating_condenser_shares[0])
        self.hc2.set_attr(pr1=1, pr2=0.99, ttd_u=3, Q=-self.district_heat * self.heating_condenser_shares[1])
        self.hc3.set_attr(pr1=1, pr2=0.99, ttd_u=3, Q=-self.district_heat * self.heating_condenser_shares[2])

        # water and steam: live steam, reheat, steam turbine inlets
        self.c48.set_attr(fluid=WATER, p=170, T=600)
        self.c62.set_attr(p=34, T=600)
        self.c65.set_attr(p=4.5)
        self.c67.set_attr(p=2)
        self.c69.set_attr(p=1)
        self.c33.set_attr(p=10)

        # water and steam: temperatures between the superheater and reheater
        # sections (assumptions)
        self.c45.set_attr(T=420)
        self.c46.set_attr(T=480)
        self.c47.set_attr(T=540)
        self.c60.set_attr(T=440)
        self.c61.set_attr(T=520)

        # water and steam: saturated liquid behind ECO3, ECO4 and the throttle
        # TV3, evaporators deliver saturated steam (assumptions)
        self.c43.set_attr(x=0)
        self.c44.set_attr(x=1)
        self.c51.set_attr(x=0)
        self.c53.set_attr(x=1)
        self.c56.set_attr(x=0)
        self.c57.set_attr(x=1)

        # district heating and cooling water
        self.c71.set_attr(fluid=WATER, T=65, p=10)
        self.c74.set_attr(T=130)
        self.c91.set_attr(fluid=WATER, T=8, p=P0)
        self.c92.set_attr(p=2)
        self.c93.set_attr(T=14)

    # -- results --------------------------------------------------------------

    def performance(self):
        """Powers, efficiencies and main states of the plant."""
        fuel_input = self.gas_turbine.fuel_input()
        return {
            "net power in MW": self.e_net.E.val,
            "gas turbine power (electric) in MW": self.e_gt_el.E.val,
            "steam turbine power (electric) in MW": self.e_st_el.E.val,
            "district heat in MW": self.district_heat,
            "fuel heat input (LHV) in MW": fuel_input,
            "net efficiency in %": 100 * self.e_net.E.val / fuel_input,
            "fuel utilisation in %": 100 * (self.e_net.E.val + self.district_heat) / fuel_input,
            "live steam mass flow in kg/s": self.c48.m.val,
            "stack temperature in degC": self.c31.T.val,
            "condenser pressure in bar": self.c70.p.val,
            "COT - TIT in K": self.gas_turbine.c12.T.val - self.gas_turbine.c13.T.val,
        }

"""ORC of the geothermal trigeneration plants of Schifflechner et al.
(2023) on its own, for the validation of appendix A.2 of the paper: a
subcritical ORC with R1233zd(E) and a water cooled condenser.

- :code:`StandaloneORC`: pump (5 - 1), preheater (1 - 2), evaporator
  (2 - 3), turbine (3 - 4) and condenser (4 - 5), the brine through
  evaporator and preheater, inputs of Table A3 of the paper.
- :code:`HeberleORC`: the same with an internal recuperator between pump
  and preheater (1 - 1') and between turbine and condenser (4 - 4'), the
  validation case of Heberle et al. (2016).
"""
from CoolProp.CoolProp import PropsSI
from scipy.optimize import minimize_scalar

from tespy.components import CycleCloser
from tespy.components import HeatExchanger
from tespy.components import MovingBoundaryHeatExchanger
from tespy.components import Pump
from tespy.components import Sink
from tespy.components import Source
from tespy.components import Turbine
from tespy.connections import Connection
from tespy.connections import Ref
from tespy.models.template import ModelTemplate
from tespy.networks import Network

from reference_trigeneration import ORC_VALIDATION
from reference_trigeneration import PLANT

WORKING_FLUID = "R1233zd(E)"


def saturation_pressure(T):
    """Saturation pressure of the working fluid in kPa at a temperature
    in degC."""
    return PropsSI("P", "T", T + 273.15, "Q", 0, WORKING_FLUID) / 1e3


class StandaloneORC(ModelTemplate):
    """The ORC on its own with a water cooled condenser, without
    recuperator and with superheated vapor at the turbine inlet: validation
    case of appendix A.2 of the paper, inputs of Table A3."""

    def _parameter_lookup(self):
        return {
            "T brine": ["Connections", "brine_I", "T"],
            "m brine": ["Connections", "brine_I", "m"],
            "T cooling water": ["Connections", "cooling_water_in", "T"],
            "p evaporation": ["Connections", "3", "p"],
            "eta_s turbine": ["Components", "turbine", "eta_s"],
            "eta_s pump": ["Components", "ORC pump", "eta_s"],
        }

    def _create_network(self):
        self.nw = Network(iterinfo=False)
        self.nw.units.set_defaults(
            temperature="degC", pressure="kPa", enthalpy="kJ/kg", power="kW", heat="kW"
        )

        # components
        self.pump = Pump("ORC pump")
        self.preheater = HeatExchanger("preheater")
        self.evaporator = HeatExchanger("evaporator")
        self.turbine = Turbine("turbine")
        self.condenser = MovingBoundaryHeatExchanger("condenser")
        self.closer = CycleCloser("ORC cycle closer")
        self.wellhead = Source("wellhead")
        self.reinjection = Sink("reinjection")
        self.cooling_water_inlet = Source("cooling water inlet")
        self.cooling_water_outlet = Sink("cooling water outlet")

        # working fluid, state numbers of Fig. 1 (a) of the paper
        self.c1 = Connection(self.pump, "out1", self.preheater, "in2", label="1")
        self.c2 = Connection(self.preheater, "out2", self.evaporator, "in2", label="2")
        self.c3 = Connection(self.evaporator, "out2", self.turbine, "in1", label="3")
        self.c4 = Connection(self.turbine, "out1", self.condenser, "in1", label="4")
        self.c5 = Connection(self.condenser, "out1", self.closer, "in1", label="5")
        self.c5_pump = Connection(self.closer, "out1", self.pump, "in1", label="5 pump")
        self.nw.add_conns(self.c1, self.c2, self.c3, self.c4, self.c5, self.c5_pump)

        # brine
        self.brine_I = Connection(self.wellhead, "out1", self.evaporator, "in1", label="brine_I")
        self.brine_II = Connection(self.evaporator, "out1", self.preheater, "in1", label="brine_II")
        self.brine_out = Connection(self.preheater, "out1", self.reinjection, "in1", label="brine_III")
        self.nw.add_conns(self.brine_I, self.brine_II, self.brine_out)

        # cooling water
        self.cooling_water_in = Connection(
            self.cooling_water_inlet, "out1", self.condenser, "in2", label="cooling_water_in"
        )
        self.cooling_water_out = Connection(
            self.condenser, "out2", self.cooling_water_outlet, "in1", label="cooling_water_out"
        )
        self.nw.add_conns(self.cooling_water_in, self.cooling_water_out)

        self.set_specifications()

    def set_specifications(self):
        data = ORC_VALIDATION

        # machines
        self.turbine.set_attr(eta_s=data["eta_turbine"])
        self.pump.set_attr(eta_s=data["eta_pump"])

        # heat exchangers: no pressure losses, pinch of the evaporator at
        # the hot end of the preheater
        self.preheater.set_attr(pr1=1, pr2=1, ttd_u=data["td_min"])
        self.evaporator.set_attr(pr1=1, pr2=1)
        self.condenser.set_attr(pr1=1, pr2=1, td_pinch=data["td_min"])

        # working fluid: saturated liquid behind preheater and condenser,
        # superheated vapor. The evaporation pressure is a first value for
        # :code:`maximise_turbine_power`, the mass flow follows from the pinch
        self.c2.set_attr(fluid={WORKING_FLUID: 1}, x=0)
        self.c3.set_attr(p=saturation_pressure(data["T_brine"] - 40), td_dew=PLANT["td_superheat"])
        self.c5.set_attr(x=0)

        # brine
        self.brine_I.set_attr(
            fluid={"water": 1}, T=data["T_brine"], p=PLANT["p_brine"], m=data["m_brine"]
        )

        # cooling water: inlet temperature and temperature rise
        self.cooling_water_in.set_attr(fluid={"water": 1}, p=300, T=data["T_cooling"])
        self.cooling_water_out.set_attr(T=Ref(self.cooling_water_in, 1, data["dT_cooling"]))

    def maximise_turbine_power(self, solve):
        """Vary the evaporation pressure until the turbine power is highest.
        :code:`solve` solves the network once."""
        def negative_power(p):
            self.c3.set_attr(p=p)
            solve()
            return self.turbine.P.val

        # evaporation between 50 degC and 10 K below the brine inlet
        bounds = (saturation_pressure(50), saturation_pressure(self.brine_I.T.val - 10))
        negative_power(minimize_scalar(negative_power, bounds=bounds, method="bounded", options={"xatol": 0.5}).x)

    def results(self):
        """Turbine power in kW and reinjection temperature in K."""
        return {"P_turbine": -self.turbine.P.val, "T_reinjection": self.brine_out.T.val_SI}


class HeberleORC(StandaloneORC):
    """The one-stage cycle of Heberle et al. (2016), Fig. 1: internal
    heat exchanger and saturated vapor at the turbine inlet."""

    def _create_network(self):
        self.nw = Network(iterinfo=False)
        self.nw.units.set_defaults(
            temperature="degC", pressure="kPa", enthalpy="kJ/kg", power="kW", heat="kW"
        )

        # components
        self.pump = Pump("ORC pump")
        self.recuperator = HeatExchanger("internal recuperator")
        self.preheater = HeatExchanger("preheater")
        self.evaporator = HeatExchanger("evaporator")
        self.turbine = Turbine("turbine")
        self.condenser = MovingBoundaryHeatExchanger("condenser")
        self.closer = CycleCloser("ORC cycle closer")
        self.wellhead = Source("wellhead")
        self.reinjection = Sink("reinjection")
        self.cooling_water_inlet = Source("cooling water inlet")
        self.cooling_water_outlet = Sink("cooling water outlet")

        # working fluid, state numbers of Fig. 1 (a) of the paper with the
        # recuperator between 1 and 1' and between 4 and 4'
        self.c1 = Connection(self.pump, "out1", self.recuperator, "in2", label="1")
        self.c1p = Connection(self.recuperator, "out2", self.preheater, "in2", label="1'")
        self.c2 = Connection(self.preheater, "out2", self.evaporator, "in2", label="2")
        self.c3 = Connection(self.evaporator, "out2", self.turbine, "in1", label="3")
        self.c4 = Connection(self.turbine, "out1", self.recuperator, "in1", label="4")
        self.c4p = Connection(self.recuperator, "out1", self.condenser, "in1", label="4'")
        self.c5 = Connection(self.condenser, "out1", self.closer, "in1", label="5")
        self.c5_pump = Connection(self.closer, "out1", self.pump, "in1", label="5 pump")
        self.nw.add_conns(self.c1, self.c1p, self.c2, self.c3, self.c4, self.c4p, self.c5, self.c5_pump)

        # brine
        self.brine_I = Connection(self.wellhead, "out1", self.evaporator, "in1", label="brine_I")
        self.brine_II = Connection(self.evaporator, "out1", self.preheater, "in1", label="brine_II")
        self.brine_out = Connection(self.preheater, "out1", self.reinjection, "in1", label="brine_III")
        self.nw.add_conns(self.brine_I, self.brine_II, self.brine_out)

        # cooling water
        self.cooling_water_in = Connection(
            self.cooling_water_inlet, "out1", self.condenser, "in2", label="cooling_water_in"
        )
        self.cooling_water_out = Connection(
            self.condenser, "out2", self.cooling_water_outlet, "in1", label="cooling_water_out"
        )
        self.nw.add_conns(self.cooling_water_in, self.cooling_water_out)

        self.set_specifications()

    def set_specifications(self):
        data = ORC_VALIDATION

        # machines
        self.turbine.set_attr(eta_s=data["eta_turbine"])
        self.pump.set_attr(eta_s=data["eta_pump"])

        # heat exchangers: no pressure losses, pinch of the evaporator at
        # the hot end of the preheater, of the recuperator at its cold end
        self.recuperator.set_attr(pr1=1, pr2=1, ttd_l=data["td_min"])
        self.preheater.set_attr(pr1=1, pr2=1, ttd_u=data["td_min"])
        self.evaporator.set_attr(pr1=1, pr2=1)
        self.condenser.set_attr(pr1=1, pr2=1, td_pinch=data["td_min"])

        # working fluid: saturated liquid behind preheater and condenser,
        # saturated vapor. The evaporation pressure is a first value for
        # :code:`maximise_turbine_power`, the mass flow follows from the pinch
        self.c2.set_attr(fluid={WORKING_FLUID: 1}, x=0)
        self.c3.set_attr(p=saturation_pressure(data["T_brine"] - 40), x=1)
        self.c5.set_attr(x=0)

        # brine
        self.brine_I.set_attr(
            fluid={"water": 1}, T=data["T_brine"], p=PLANT["p_brine"], m=data["m_brine"]
        )

        # cooling water: inlet temperature and temperature rise
        self.cooling_water_in.set_attr(fluid={"water": 1}, p=300, T=data["T_cooling"])
        self.cooling_water_out.set_attr(T=Ref(self.cooling_water_in, 1, data["dT_cooling"]))

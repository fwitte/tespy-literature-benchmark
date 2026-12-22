"""Recuperated ORC in off-design operation after Dickes et al. (2017).

Test rig ORC1 of the paper: 3 kWe unit with R245fa, diaphragm pump and
scroll expander with variable speed, recuperator, evaporator heated by
thermal oil and an air cooled condenser.

Topology of Fig. 2 of the paper, with its names (su = supply, ex =
exhaust): pump (pp_su - pp_ex), cold side of the recuperator (pp_ex -
ev_su), evaporator heated by the thermal oil (ev_su - ev_ex), high pressure
line (ev_ex - exp_su), expander (exp_su - exp_ex), hot side of the
recuperator (exp_ex - cd_su), condenser cooled by air (cd_su - cd_ex), low
pressure line back to the pump (cd_ex - pp_su). Pump and expander are
adiabatic machines with their heat loss to the ambient in a heat exchanger
behind them (pp_adiabatic, exp_adiabatic are the states in between).

The model has no design point. As in the paper, every state follows from
the boundary conditions only: supply state and flow of heat source and heat
sink, speed of pump and expander and the subcooling at the pump supply (the
charge of the rig is not known). The component laws of the paper are user
defined equations on plain TESPy components, see :py:mod:`laws`.

Specifications:

- pump and expander: mass flow from speed, supply density and the swept
  volume with its volumetric efficiency; power from the isentropic
  efficiency; heat loss to the ambient,
- heat exchangers: duty as a fraction of the duty with a pinch of zero, no
  pressure losses,
- pipelines: pressure drop and heat loss lumped in front of the expander,
  pressure drop lumped in front of the pump,
- working fluid: subcooling at the pump supply,
- thermal oil and air: supply temperature, pressure and mass flow.

:py:class:`ORC1ConstantEfficiency` and :py:class:`ORC1Polynomial` are the
two model families, calibrated to the 45 measured points on creation.
"""
from tespy.components import CycleCloser
from tespy.components import HeatExchanger
from tespy.components import Pump
from tespy.components import SimpleHeatExchanger
from tespy.components import Sink
from tespy.components import Source
from tespy.components import Turbine
from tespy.connections import Connection
from tespy.models.template import ModelTemplate
from tespy.networks import Network
from tespy.tools import UserDefinedEquation
from tespy.tools.fluid_properties import isentropic
from tespy.tools.fluid_properties.wrappers import IncompressibleFluidWrapper

import laws
import reference_orc


# -- user defined equations --------------------------------------------------
# the parameters of every equation are the calibration and the dictionary
# of the operating point (N_pp, N_exp in 1/min, T_amb in K). The factors at
# the end scale the residuals to a similar magnitude.

def pump_flow_func(ude):
    """Eq. B.2: m = rho_su N V_dis eps_vol."""
    c_in, c_out = ude.conns
    law, point = ude.params["law"], ude.params["point"]
    V = law.V_pp(point["N_pp"], c_out.p.val_SI / c_in.p.val_SI)
    return (c_in.m.val_SI - point["N_pp"] / 60 * V / c_in.calc_vol()) * 1e2


def machine_flow_dependents(ude):
    c_in, c_out = ude.conns
    return [c_in.m, c_in.p, c_in.h, c_out.p]


def pump_efficiency_func(ude):
    """Eq. B.1: W_mec = m (h_ex,is - h_su) / eps_is."""
    c_in, c_out = ude.conns
    law, point = ude.params["law"], ude.params["point"]
    eps = law.eps_is_pp(point["N_pp"], c_out.p.val_SI / c_in.p.val_SI)
    h_out_s = isentropic(c_in.p.val_SI, c_in.h.val_SI, c_out.p.val_SI, c_in.fluid_data, c_in.mixing_rule)
    return (h_out_s - c_in.h.val_SI - eps * (c_out.h.val_SI - c_in.h.val_SI)) / 1e3


def expander_flow_func(ude):
    """Eq. B.5: m = rho_su N V_dis eps_vol."""
    c_in, c_out = ude.conns
    law, point = ude.params["law"], ude.params["point"]
    rho = 1 / c_in.calc_vol()
    V = law.V_exp(rho, c_in.p.val_SI / c_out.p.val_SI, point["N_exp"])
    return (c_in.m.val_SI - point["N_exp"] / 60 * V * rho) * 1e2


def expander_efficiency_func(ude):
    """Eq. B.4: W_mec = eps_is m (h_su - h_ex,is)."""
    c_in, c_out = ude.conns
    law, point = ude.params["law"], ude.params["point"]
    eps = law.eps_is_exp(1 / c_in.calc_vol(), c_in.p.val_SI / c_out.p.val_SI, point["N_exp"])
    h_out_s = isentropic(c_in.p.val_SI, c_in.h.val_SI, c_out.p.val_SI, c_in.fluid_data, c_in.mixing_rule)
    return (c_in.h.val_SI - c_out.h.val_SI - eps * (c_in.h.val_SI - h_out_s)) / 1e3


def machine_dependents(ude):
    c_in, c_out = ude.conns
    return [c_in.p, c_in.h, c_out.p, c_out.h]


def machine_heat_loss_func(ude):
    """Eq. B.3 and B.6: heat loss AU (T_mean - T_amb) of pump or expander,
    with the mean of supply and exhaust temperature. The connections are
    the supply of the machine and inlet and outlet of the loss."""
    c_su, c_in, c_out = ude.conns
    T_mean = (c_su.calc_T() + c_out.calc_T()) / 2
    Q_loss = ude.params["AU"] * (T_mean - ude.params["point"]["T_amb"])
    return (c_in.m.val_SI * (c_in.h.val_SI - c_out.h.val_SI) - Q_loss) / 1e2


def machine_heat_loss_dependents(ude):
    c_su, c_in, c_out = ude.conns
    return [c_in.m, c_in.h, c_su.p, c_su.h, c_out.p, c_out.h]


def thermal_efficiency_func(ude):
    """Eq. B.7: Q = eps_th Q_max, with the duty of a pinch of zero. The
    thermal efficiency is limited to 1: some measured points are slightly
    above it and the polynomial follows them."""
    hot_in, cold_in, cold_out = ude.conns
    eps = min(ude.params["eps"](hot_in.m.val_SI, cold_in.m.val_SI), 1.0)
    Q_max = laws.q_max(
        hot_in.m.val_SI, hot_in.p.val_SI, hot_in.h.val_SI, hot_in.fluid_data,
        cold_in.m.val_SI, cold_in.p.val_SI, cold_in.h.val_SI, cold_in.fluid_data,
    )
    Q = cold_in.m.val_SI * (cold_out.h.val_SI - cold_in.h.val_SI)
    return (Q - eps * Q_max) / 1e3


def thermal_efficiency_dependents(ude):
    hot_in, cold_in, cold_out = ude.conns
    dependents = [hot_in.m, hot_in.p, hot_in.h, cold_in.p, cold_in.h, cold_out.h]
    if cold_in.m is not hot_in.m:
        dependents.append(cold_in.m)
    return dependents


def line_pressure_drop_func(ude):
    """Eq. B.22 and B.23: dp = K m^2 / rho_su + B, not negative (as in the
    code of the paper, ORCmKit)."""
    c_in, c_out = ude.conns
    dp = max(ude.params["K"] * c_in.m.val_SI ** 2 * c_in.calc_vol() + ude.params["B"], 0.0)
    return (c_in.p.val_SI - c_out.p.val_SI - dp) / 1e4


def line_pressure_drop_dependents(ude):
    c_in, c_out = ude.conns
    return [c_in.m, c_in.p, c_in.h, c_out.p]


def line_heat_loss_func(ude):
    """Eq. B.24: Q_loss = AU (T_su - T_amb)."""
    c_in, c_out = ude.conns
    Q_loss = ude.params["AU"] * (c_in.calc_T() - ude.params["point"]["T_amb"])
    return (c_in.m.val_SI * (c_in.h.val_SI - c_out.h.val_SI) - Q_loss) / 1e2


def line_heat_loss_dependents(ude):
    c_in, c_out = ude.conns
    return [c_in.m, c_in.p, c_in.h, c_out.h]


class ORC1(ModelTemplate):
    """Test rig ORC1 of Dickes et al. (2017) with one family of component
    laws (:code:`family`: "CstEff" or "PolEff")."""

    family = None

    def _parameter_lookup(self):
        return {
            "m oil": ["Connections", "oil_su", "m"],
            "T oil": ["Connections", "oil_su", "T"],
            "m air": ["Connections", "air_su", "m"],
            "T air": ["Connections", "air_su", "T"],
            "subcooling": ["Connections", "pp_su", "td_bubble"],
            "N_pp": {"set": lambda value: self.point.update(N_pp=value)},
            "N_exp": {"set": lambda value: self.point.update(N_exp=value)},
        }

    def _create_network(self):
        self.fluids = laws.Fluids(reference_orc.DATA)
        self.states = laws.measured_states(reference_orc.DATA, self.fluids)
        self.law = laws.Calibration(self.states, self.family)
        self.point = {}

        self.nw = Network(iterinfo=False)
        self.nw.units.set_defaults(
            temperature="degC", pressure="bar", enthalpy="kJ/kg", power="W", heat="W",
            temperature_difference="delta_degC"
        )

        # components
        self.cycle_closer = CycleCloser("cycle closer")
        self.pump = Pump("pump")
        self.pump_loss = SimpleHeatExchanger("pump heat loss")
        self.recuperator = HeatExchanger("recuperator")
        self.evaporator = HeatExchanger("evaporator")
        self.hp_line = SimpleHeatExchanger("high pressure line")
        self.expander = Turbine("expander")
        self.expander_loss = SimpleHeatExchanger("expander heat loss")
        self.condenser = HeatExchanger("condenser")
        self.lp_line = SimpleHeatExchanger("low pressure line")
        self.oil_source = Source("oil source")
        self.oil_sink = Sink("oil sink")
        self.air_source = Source("air source")
        self.air_sink = Sink("air sink")

        # working fluid, names of the paper: su = supply, ex = exhaust
        self.pp_su = Connection(self.cycle_closer, "out1", self.pump, "in1", label="pp_su")
        self.pp_adiabatic = Connection(self.pump, "out1", self.pump_loss, "in1", label="pp_adiabatic")
        self.pp_ex = Connection(self.pump_loss, "out1", self.recuperator, "in2", label="pp_ex")
        self.ev_su = Connection(self.recuperator, "out2", self.evaporator, "in2", label="ev_su")
        self.ev_ex = Connection(self.evaporator, "out2", self.hp_line, "in1", label="ev_ex")
        self.exp_su = Connection(self.hp_line, "out1", self.expander, "in1", label="exp_su")
        self.exp_adiabatic = Connection(self.expander, "out1", self.expander_loss, "in1", label="exp_adiabatic")
        self.exp_ex = Connection(self.expander_loss, "out1", self.recuperator, "in1", label="exp_ex")
        self.cd_su = Connection(self.recuperator, "out1", self.condenser, "in1", label="cd_su")
        self.cd_ex = Connection(self.condenser, "out1", self.lp_line, "in1", label="cd_ex")
        self.lp_ex = Connection(self.lp_line, "out1", self.cycle_closer, "in1", label="lp_ex")
        self.nw.add_conns(
            self.pp_su, self.pp_adiabatic, self.pp_ex, self.ev_su, self.ev_ex, self.exp_su,
            self.exp_adiabatic, self.exp_ex, self.cd_su, self.cd_ex, self.lp_ex,
        )

        # thermal oil
        self.oil_su = Connection(self.oil_source, "out1", self.evaporator, "in1", label="oil_su")
        self.oil_ex = Connection(self.evaporator, "out1", self.oil_sink, "in1", label="oil_ex")
        self.nw.add_conns(self.oil_su, self.oil_ex)

        # air
        self.air_su = Connection(self.air_source, "out1", self.condenser, "in2", label="air_su")
        self.air_ex = Connection(self.condenser, "out2", self.air_sink, "in1", label="air_ex")
        self.nw.add_conns(self.air_su, self.air_ex)

        self.set_specifications()
        self.set_operating_point(1)

    def set_specifications(self):
        """Everything that does not change with the operating point: the
        component laws of the paper as user defined equations and the
        fluids."""
        law, point = self.law, self.point
        machine = {"law": law, "point": point}

        # pump: flow (Eq. B.2), efficiency (Eq. B.1), heat loss (Eq. B.3)
        self.pump_flow = UserDefinedEquation(
            "pump flow", pump_flow_func, machine_flow_dependents,
            conns=[self.pp_su, self.pp_adiabatic], params=machine
        )
        self.pump_efficiency = UserDefinedEquation(
            "pump efficiency", pump_efficiency_func, machine_dependents,
            conns=[self.pp_su, self.pp_adiabatic], params=machine
        )
        self.pump_heat_loss = UserDefinedEquation(
            "pump heat loss", machine_heat_loss_func, machine_heat_loss_dependents,
            conns=[self.pp_su, self.pp_adiabatic, self.pp_ex],
            params={"AU": law.AU_pp, "point": point}
        )

        # expander: flow (Eq. B.5), efficiency (Eq. B.4), heat loss (Eq. B.6)
        self.expander_flow = UserDefinedEquation(
            "expander flow", expander_flow_func, machine_flow_dependents,
            conns=[self.exp_su, self.exp_adiabatic], params=machine
        )
        self.expander_efficiency = UserDefinedEquation(
            "expander efficiency", expander_efficiency_func, machine_dependents,
            conns=[self.exp_su, self.exp_adiabatic], params=machine
        )
        self.expander_heat_loss = UserDefinedEquation(
            "expander heat loss", machine_heat_loss_func, machine_heat_loss_dependents,
            conns=[self.exp_su, self.exp_adiabatic, self.exp_ex],
            params={"AU": law.AU_exp, "point": point}
        )

        # heat exchangers: thermal efficiency (Eq. B.7)
        self.recuperator_heat = UserDefinedEquation(
            "recuperator thermal efficiency", thermal_efficiency_func, thermal_efficiency_dependents,
            conns=[self.exp_ex, self.pp_ex, self.ev_su], params={"eps": law.eps_rec}
        )
        self.evaporator_heat = UserDefinedEquation(
            "evaporator thermal efficiency", thermal_efficiency_func, thermal_efficiency_dependents,
            conns=[self.oil_su, self.ev_su, self.ev_ex], params={"eps": law.eps_ev}
        )
        self.condenser_heat = UserDefinedEquation(
            "condenser thermal efficiency", thermal_efficiency_func, thermal_efficiency_dependents,
            conns=[self.cd_su, self.air_su, self.air_ex], params={"eps": law.eps_cd}
        )

        # pipelines: pressure drop (Eq. B.22, B.23) and heat loss (Eq. B.24)
        self.hp_pressure_drop = UserDefinedEquation(
            "high pressure line pressure drop", line_pressure_drop_func, line_pressure_drop_dependents,
            conns=[self.ev_ex, self.exp_su], params={"K": law.K_hp, "B": law.B_hp}
        )
        self.hp_heat_loss = UserDefinedEquation(
            "high pressure line heat loss", line_heat_loss_func, line_heat_loss_dependents,
            conns=[self.ev_ex, self.exp_su], params={"AU": law.AU_hp, "point": point}
        )
        self.lp_pressure_drop = UserDefinedEquation(
            "low pressure line pressure drop", line_pressure_drop_func, line_pressure_drop_dependents,
            conns=[self.cd_ex, self.lp_ex], params={"K": law.K_lp, "B": law.B_lp}
        )
        self.nw.add_ude(
            self.pump_flow, self.pump_efficiency, self.pump_heat_loss, self.expander_flow,
            self.expander_efficiency, self.expander_heat_loss, self.recuperator_heat,
            self.evaporator_heat, self.condenser_heat, self.hp_pressure_drop, self.hp_heat_loss,
            self.lp_pressure_drop,
        )

        # components: the pressure drops are lumped in the two lines, the
        # low pressure line has no heat loss
        self.pump_loss.set_attr(pr=1)
        self.expander_loss.set_attr(pr=1)
        self.recuperator.set_attr(pr1=1, pr2=1)
        self.evaporator.set_attr(pr1=1, pr2=1)
        self.condenser.set_attr(pr1=1, pr2=1)
        self.lp_line.set_attr(Q=0)

        # working fluid
        self.pp_su.set_attr(fluid={laws.WORKING_FLUID: 1})

        # thermal oil and air
        self.oil_su.set_attr(
            fluid={laws.OIL: 1}, fluid_engines={laws.OIL: IncompressibleFluidWrapper},
            fluid_wrapper_kwargs={laws.OIL: self.fluids.oil_properties}, p=laws.P_OIL / 1e5
        )
        self.air_su.set_attr(fluid={laws.AIR: 1}, p=laws.P_AIR / 1e5)

    def set_operating_point(self, point):
        """Boundary conditions of a measured point of Table A.6."""
        data, state = reference_orc.DATA.loc[point], self.states.loc[point]

        # thermal oil and air
        self.oil_su.set_attr(m=data["m_htf_h"], T=data["T_htf_h_su"])
        self.air_su.set_attr(m=data["m_htf_c"], T=data["T_htf_c_su"])

        # working fluid
        self.pp_su.set_attr(td_bubble=state["dT_sc"])

        # speeds and ambient temperature of the user defined equations
        self.point.update(N_pp=data["N_pp"], N_exp=data["N_exp"], T_amb=state["T_amb"])

    # -- results --------------------------------------------------------------

    def thermal_efficiency(self):
        """Net power of expander and pump per evaporator heat in %."""
        heat = self.ev_ex.h.val_SI - self.ev_su.h.val_SI
        expander = self.exp_su.h.val_SI - self.exp_adiabatic.h.val_SI
        pump = self.pp_adiabatic.h.val_SI - self.pp_su.h.val_SI
        return 100 * (expander - pump) / heat

    def temperatures(self):
        """Temperatures of the working fluid in degC by state."""
        conns = [self.pp_su, self.pp_ex, self.ev_su, self.ev_ex, self.exp_su, self.exp_ex, self.cd_su, self.cd_ex]
        return {c.label: c.T.val for c in conns}


class ORC1ConstantEfficiency(ORC1):
    family = "CstEff"


class ORC1Polynomial(ORC1):
    family = "PolEff"

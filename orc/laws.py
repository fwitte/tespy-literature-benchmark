"""Component laws of the ORC models of Dickes et al. (2017) and their
calibration to the measurements of the test rig ORC1.

The paper compares three families of component models. Two of them are
implemented here, with the equations of its Appendix B:

- constant efficiency (CstEff, Eq. B.1 to B.7): isentropic and volumetric
  efficiency of pump and expander and the thermal efficiency of the heat
  exchangers are constants,
- polynomial regression (PolEff, Eq. B.8 to B.14): the same efficiencies are
  second order polynomials of the operating conditions.

Both use the pipeline losses of Appendix B.4 and a heat loss of pump and
expander to the ambient. The calibrated parameters are not printed in the
paper, they are fitted here to the measurements of Table A.6.

All functions work on pressure in Pa, enthalpy in J/kg and the fluid data
dictionaries of TESPy, so the calibration (no network) and the user defined
equations of the TESPy model evaluate the same code.
"""
import itertools

import numpy as np
import pandas as pd

from tespy.tools.fluid_properties import CoolPropWrapper
from tespy.tools.fluid_properties import T_mix_ph
from tespy.tools.fluid_properties import T_sat_p
from tespy.tools.fluid_properties import h_mix_pQ
from tespy.tools.fluid_properties import h_mix_pT
from tespy.tools.fluid_properties import isentropic
from tespy.tools.fluid_properties import v_mix_ph
from tespy.tools.fluid_properties.wrappers import IncompressibleFluidWrapper

WORKING_FLUID = "R245fa"
OIL = "oil"
AIR = "air"
P_OIL = 2e5
P_AIR = 1.013e5


def fluid_data(name, wrapper):
    return {name: {"wrapper": wrapper, "mass_fraction": 1.0}}


def condenses(fluid):
    """A pure fluid with a two-phase region."""
    return isinstance(next(iter(fluid.values()))["wrapper"], CoolPropWrapper)


# -- heat exchanger: maximum heat transfer -----------------------------------

def q_max(m_hot, p_hot, h_hot, hot, m_cold, p_cold, h_cold, cold):
    """Heat transfer of a counter flow heat exchanger with a pinch of zero.

    The pinch is at one of the two ends or at an internal saturation point:
    the dew point of the hot fluid or the bubble point of the cold fluid.
    :code:`hot` and :code:`cold` are fluid data dictionaries, the states are
    the supply states.
    """
    T_hot = T_mix_ph(p_hot, h_hot, hot)
    T_cold = T_mix_ph(p_cold, h_cold, cold)
    if T_hot <= T_cold:
        return 0.0
    limits = [
        m_hot * (h_hot - h_mix_pT(p_hot, T_cold, hot)),
        m_cold * (h_mix_pT(p_cold, T_hot, cold) - h_cold),
    ]
    if condenses(hot):
        T_dew = T_sat_p(p_hot, hot)
        if T_cold < T_dew < T_hot:
            limits.append(
                m_hot * (h_hot - h_mix_pQ(p_hot, 1, hot))
                + m_cold * (h_mix_pT(p_cold, T_dew, cold) - h_cold)
            )
    if condenses(cold):
        T_bubble = T_sat_p(p_cold, cold)
        if T_cold < T_bubble < T_hot:
            limits.append(
                m_cold * (h_mix_pQ(p_cold, 0, cold) - h_cold)
                + m_hot * (h_hot - h_mix_pT(p_hot, T_bubble, hot))
            )
    return min(limits)


# -- efficiency laws ---------------------------------------------------------

class Constant:
    """Constant value, the mean of the calibration data (CstEff)."""

    def __init__(self, X, y):
        self.value = float(np.mean(y))

    def __call__(self, *x):
        return self.value


class Polynomial:
    """Second order polynomial of two or three variables (PolEff): all
    terms up to a total degree of two, 6 coefficients for two and 10 for
    three variables. Eq. 2 of the paper writes the sums up to the second
    power of every variable (9 and 27 coefficients), but only the total
    degree form reproduces the errors of its Table C.8. The variables are
    scaled with the calibration data and limited to its range, the result to
    the range of the fitted values."""

    def __init__(self, X, y):
        X = np.asarray(X, dtype=float)
        self.lower, self.upper = X.min(axis=0), X.max(axis=0)
        self.exponents = [
            e for e in itertools.product(range(3), repeat=X.shape[1]) if sum(e) <= 2
        ]
        self.coefficients = np.linalg.lstsq(self._terms(X), y, rcond=None)[0]
        self.y_range = (float(np.min(y)), float(np.max(y)))

    def _terms(self, X):
        scaled = (np.clip(X, self.lower, self.upper) - self.lower) / (self.upper - self.lower)
        return np.column_stack([np.prod(scaled ** np.array(e), axis=1) for e in self.exponents])

    def __call__(self, *x):
        value = float(self._terms(np.array([x], dtype=float))[0] @ self.coefficients)
        return min(max(value, self.y_range[0]), self.y_range[1])


def heat_loss_coefficient(Q_loss, dT):
    """AU of Q = AU * dT, least squares through the origin, not negative."""
    return max(float(np.sum(Q_loss * dT) / np.sum(dT ** 2)), 0.0)


# -- measurements ------------------------------------------------------------

def oil_properties(data):
    """Heat capacity of the thermal oil (Pirobloc HTF-Basic, no data in the
    paper): linear in temperature, fitted to the evaporator balance of the
    reconciled measurements."""
    wf = fluid_data(WORKING_FLUID, CoolPropWrapper(WORKING_FLUID))
    p = data["p_pp_ex"].to_numpy() * 1e5
    Q = data["m_wf"].to_numpy() / 1e3 * np.array([
        h_mix_pT(p_i, T_out + 273.15, wf) - h_mix_pT(p_i, T_in + 273.15, wf)
        for p_i, T_in, T_out in zip(p, data["T_ev_su"], data["T_ev_ex"])
    ])
    cp = Q / (data["m_htf_h"] * (data["T_htf_h_su"] - data["T_htf_h_ex"]))
    T_mean = (data["T_htf_h_su"] + data["T_htf_h_ex"]) / 2
    slope, intercept = np.polyfit(T_mean - 100, cp, 1)
    T = np.linspace(60.0, 140.0, 9)
    return {
        "temperature_data": T + 273.15,
        "heat_capacity_data": slope * (T - 100) + intercept,
        "density_data": np.full(T.shape, 800.0),
        "viscosity_data": np.full(T.shape, 1e-3),
    }


class Fluids:
    """Fluid data of working fluid, thermal oil and air."""

    def __init__(self, data):
        self.oil_properties = oil_properties(data)
        self.wf = fluid_data(WORKING_FLUID, CoolPropWrapper(WORKING_FLUID))
        self.oil = fluid_data(OIL, IncompressibleFluidWrapper(OIL, **self.oil_properties))
        self.air = fluid_data(AIR, CoolPropWrapper(AIR))


def measured_states(data, fluids):
    """States, duties and performance figures of every measured point.

    Read from the table: pressures, temperatures, flows, powers, speeds.
    Derived here:

    - The recuperator outlet towards the condenser is at saturation in most
      points (two-phase), its enthalpy follows from the liquid side balance
      of the recuperator.
    - The condenser duty goes down to the pump supply state, the low
      pressure line has a pressure drop but no heat loss (the condenser
      outlet temperature is not measured).
    - A supply temperature of the expander below saturation (point 44) is
      read as saturated vapour.
    - The ambient temperature is the air supply temperature.
    """
    wf = fluids.wf
    rows = []
    for point, d in data.iterrows():
        m = d["m_wf"] / 1e3
        p_pp_su, p_pp_ex = d["p_pp_su"] * 1e5, d["p_pp_ex"] * 1e5
        p_exp_su, p_exp_ex = d["p_exp_su"] * 1e5, d["p_exp_ex"] * 1e5
        T_amb = d["T_htf_c_su"] + 273.15
        h_pp_su = h_mix_pT(p_pp_su, d["T_pp_su"] + 273.15, wf)
        h_pp_ex = h_mix_pT(p_pp_ex, d["T_pp_ex"] + 273.15, wf)
        h_ev_su = h_mix_pT(p_pp_ex, d["T_ev_su"] + 273.15, wf)
        h_ev_ex = h_mix_pT(p_pp_ex, d["T_ev_ex"] + 273.15, wf)
        T_exp_su = max(d["T_exp_su"] + 273.15, T_sat_p(p_exp_su, wf) + 0.01)
        h_exp_su = h_mix_pT(p_exp_su, T_exp_su, wf)
        h_exp_ex = h_mix_pT(p_exp_ex, d["T_exp_ex"] + 273.15, wf)
        h_cd_su = h_exp_ex - (h_ev_su - h_pp_ex)
        h_oil_su = h_mix_pT(P_OIL, d["T_htf_h_su"] + 273.15, fluids.oil)
        h_air_su = h_mix_pT(P_AIR, T_amb, fluids.air)

        rho_pp_su = 1 / v_mix_ph(p_pp_su, h_pp_su, wf)
        rho_exp_su = 1 / v_mix_ph(p_exp_su, h_exp_su, wf)
        Q_rec, Q_ev, Q_cd = m * (h_ev_su - h_pp_ex), m * (h_ev_ex - h_ev_su), m * (h_cd_su - h_pp_su)
        rows.append({
            "point": point, "m": m, "T_amb": T_amb,
            "m_oil": d["m_htf_h"], "h_oil_su": h_oil_su, "m_air": d["m_htf_c"], "h_air_su": h_air_su,
            "N_pp": d["N_pp"], "N_exp": d["N_exp"],
            "p_pp_su": p_pp_su, "p_pp_ex": p_pp_ex, "p_exp_su": p_exp_su, "p_exp_ex": p_exp_ex,
            "h_pp_su": h_pp_su, "h_pp_ex": h_pp_ex, "h_ev_su": h_ev_su, "h_ev_ex": h_ev_ex,
            "h_exp_su": h_exp_su, "h_exp_ex": h_exp_ex, "h_cd_su": h_cd_su,
            "T_pp_su": d["T_pp_su"] + 273.15, "T_pp_ex": d["T_pp_ex"] + 273.15,
            "T_ev_ex": d["T_ev_ex"] + 273.15, "T_exp_su": T_exp_su, "T_exp_ex": d["T_exp_ex"] + 273.15,
            "dT_sc": T_sat_p(p_pp_su, wf) - d["T_pp_su"] - 273.15,
            "rho_pp_su": rho_pp_su, "rho_exp_su": rho_exp_su,
            "rp_pp": p_pp_ex / p_pp_su, "rp_exp": p_exp_su / p_exp_ex,
            "Q_ev": Q_ev, "Q_rec": Q_rec, "Q_cd": Q_cd, "W_pp": d["W_pp"], "W_exp": d["W_exp"],
            # performance figures of the components
            "dh_s_pp": isentropic(p_pp_su, h_pp_su, p_pp_ex, wf) - h_pp_su,
            "dh_s_exp": h_exp_su - isentropic(p_exp_su, h_exp_su, p_exp_ex, wf),
            "V_pp": m / rho_pp_su / (d["N_pp"] / 60), "V_exp": m / rho_exp_su / (d["N_exp"] / 60),
            "Q_max_rec": q_max(m, p_exp_ex, h_exp_ex, wf, m, p_pp_ex, h_pp_ex, wf),
            "Q_max_ev": q_max(d["m_htf_h"], P_OIL, h_oil_su, fluids.oil, m, p_pp_ex, h_ev_su, wf),
            "Q_max_cd": q_max(m, p_exp_ex, h_cd_su, wf, d["m_htf_c"], P_AIR, h_air_su, fluids.air),
            "phi_hp": m ** 2 * v_mix_ph(p_pp_ex, h_ev_ex, wf),
            "phi_lp": m ** 2 * v_mix_ph(p_exp_ex, h_pp_su, wf),
        })
    return pd.DataFrame(rows).set_index("point")


# -- calibration -------------------------------------------------------------

class Calibration:
    """Parameters of all component laws of one model family, fitted to the
    measured states.

    Efficiencies are a :py:class:`Constant` (:code:`"CstEff"`) or a
    :py:class:`Polynomial` (:code:`"PolEff"`) with the variables of Eq. B.8
    to B.14. The swept volume is not known: volumetric efficiency times
    swept volume is calibrated as one figure in m3 per revolution. Heat loss
    coefficients and the pipeline losses are the same in both families.
    """

    def __init__(self, states, family):
        s = states
        law = {"CstEff": Constant, "PolEff": Polynomial}[family]
        self.family = family
        pump = s[["N_pp", "rp_pp"]].to_numpy()
        expander = s[["rho_exp_su", "rp_exp", "N_exp"]].to_numpy()
        self.eps_is_pp = law(pump, s["m"] * s["dh_s_pp"] / s["W_pp"])
        self.V_pp = law(pump, s["V_pp"])
        self.eps_is_exp = law(expander, s["W_exp"] / (s["m"] * s["dh_s_exp"]))
        self.V_exp = law(expander, s["V_exp"])
        self.eps_rec = law(s[["m", "m"]].to_numpy(), s["Q_rec"] / s["Q_max_rec"])
        self.eps_ev = law(s[["m_oil", "m"]].to_numpy(), s["Q_ev"] / s["Q_max_ev"])
        self.eps_cd = law(s[["m", "m_air"]].to_numpy(), s["Q_cd"] / s["Q_max_cd"])

        self.AU_pp = heat_loss_coefficient(
            s["W_pp"] - s["m"] * (s["h_pp_ex"] - s["h_pp_su"]),
            (s["T_pp_su"] + s["T_pp_ex"]) / 2 - s["T_amb"]
        )
        self.AU_exp = heat_loss_coefficient(
            s["m"] * (s["h_exp_su"] - s["h_exp_ex"]) - s["W_exp"],
            (s["T_exp_su"] + s["T_exp_ex"]) / 2 - s["T_amb"]
        )
        self.AU_hp = heat_loss_coefficient(
            s["m"] * (s["h_ev_ex"] - s["h_exp_su"]), s["T_ev_ex"] - s["T_amb"]
        )
        # Eq. B.22: dp = K phi + B
        self.K_hp, self.B_hp = np.polyfit(s["phi_hp"], s["p_pp_ex"] - s["p_exp_su"], 1)
        self.K_lp, self.B_lp = np.polyfit(s["phi_lp"], s["p_exp_ex"] - s["p_pp_su"], 1)

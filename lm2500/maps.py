"""Compressor and turbine with the component maps of Haglind and Elmegaard
(2009), Figs. 5 to 10, as custom TESPy components.

TESPy's own :code:`TurboCompressor` reads its map with the corrected speed
from the inlet temperature only, i.e. for a constant mechanical speed, and
the :code:`Turbine` has no map. The gas generator of the LM2500+ changes its
speed with the load, so the compressor and the compressor turbine map share
the spool speed as a variable:

- :code:`MapCompressor`: corrected mass flow, pressure ratio and isentropic
  efficiency over the relative corrected speed and the auxiliary coordinate
  beta (0 at the surge line, 1 at choke along a speed line, Fig. 1 of the
  paper). Variables: the relative mechanical speed :code:`speed` and
  :code:`beta`.
- :code:`MapTurbine`: corrected mass flow and isentropic efficiency over the
  relative corrected speed and the pressure ratio. Variable: :code:`speed`;
  the power turbine runs at the fixed speed of the generator.

The relative corrected speed is the relative mechanical speed times
sqrt(T_in,design / T_in), the corrected mass flow is
m sqrt(T_in / T_std) / (p_in / p_std) (Eqs. 7 and 8 of the paper, the gas
constant of air for every stream). As in DNA, the simulation tool of the
paper (Section 2.2), the design point lies on the speed line 1 at its design
pressure ratio. Mass flow and efficiency are scaled linearly to the design
values in the first offdesign evaluation, the pressure ratio is not scaled.
"""
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.optimize import brentq

from tespy.components import Compressor
from tespy.components import Turbine
from tespy.tools.data_containers import ComponentParameter
from tespy.tools.data_containers import OptionalEquation
from tespy.tools.fluid_properties import isentropic

import map_data

T_STD = 288.15
P_STD = 101325


class Line:
    """Monotone cubic interpolation, linear extrapolation outside."""

    def __init__(self, x, y):
        self.x = np.asarray(x, dtype=float)
        self.y = np.asarray(y, dtype=float)
        self.spline = PchipInterpolator(self.x, self.y)
        self.slope = self.spline.derivative()

    def __call__(self, x):
        if x < self.x[0]:
            return float(self.y[0] + self.slope(self.x[0]) * (x - self.x[0]))
        if x > self.x[-1]:
            return float(self.y[-1] + self.slope(self.x[-1]) * (x - self.x[-1]))
        return float(self.spline(x))


class SpeedLines:
    """A quantity on the speed lines of a map: interpolated along a line at
    the coordinate, then linearly across the speeds."""

    def __init__(self, lines):
        self.speeds = np.array(sorted(lines), dtype=float)
        self.lines = [lines[n] for n in sorted(lines)]

    def __call__(self, speed, coordinate):
        # linear across the speeds: a monotone cubic sets the end slope at
        # the last speed line to about zero, where the design point lies
        values = [line(coordinate) for line in self.lines]
        i = int(np.clip(np.searchsorted(self.speeds, speed) - 1, 0, len(self.speeds) - 2))
        n0, n1 = self.speeds[i], self.speeds[i + 1]
        return float(values[i] + (values[i + 1] - values[i]) * (speed - n0) / (n1 - n0))


def beta_coordinate(flow, pr):
    """Normalized arc length along a speed line, 0 at the surge line and 1 at
    the choke end, measured in the axis ranges of Fig. 5 (100 kg/s, 35).
    The same rule on every line makes equal beta a common auxiliary line,
    independent of how many points were digitized on a line."""
    steps = np.hypot(np.diff(flow) / 100, np.diff(pr) / 35)
    length = np.concatenate(([0], np.cumsum(steps)))
    return length / length[-1]


def compressor_map():
    """Corrected mass flow, pressure ratio and efficiency over beta."""
    flow, pr, eta = {}, {}, {}
    for n, points in map_data.COMPRESSOR.items():
        points = np.array(points)
        beta = beta_coordinate(points[:, 0], points[:, 1])
        flow[n] = Line(beta, points[:, 0])
        pr[n] = Line(beta, points[:, 1])
        eta[n] = Line(beta, points[:, 2] / 100)
    return SpeedLines(flow), SpeedLines(pr), SpeedLines(eta)


def design_beta(pr_design):
    """Beta of the design pressure ratio on the speed line 1."""
    pr = compressor_map()[1]
    return brentq(lambda b: pr(1, b) - pr_design, -0.5, 1.5)


def turbine_map(data):
    """Corrected mass flow and efficiency over the pressure ratio."""
    flow, eta = {}, {}
    for n, curves in data.items():
        f, e = np.array(curves["flow"]), np.array(curves["eta"])
        flow[n] = Line(f[:, 0], f[:, 1])
        eta[n] = Line(e[:, 0], e[:, 1] / 100)
    return SpeedLines(flow), SpeedLines(eta)


def corrected_flow(conn):
    """Corrected mass flow of Eq. 7."""
    return conn.m.val_SI * np.sqrt(conn.calc_T() / T_STD) / (conn.p.val_SI / P_STD)


class MapCompressor(Compressor):
    """Compressor with the map of Figs. 5 and 6, see the module docs."""

    def get_parameters(self):
        parameters = super().get_parameters()
        parameters.update({
            "speed": ComponentParameter(
                min_val=0.2, max_val=1.3, val=1, description="relative mechanical speed", _allows_var=True
            ),
            "beta": ComponentParameter(
                min_val=-0.5, max_val=1.5, val=0.5, description="auxiliary map coordinate", _allows_var=True
            ),
            "map_flow": OptionalEquation(
                num_eq_sets=1, func=self.map_flow_func, dependents=self.map_dependents,
                elements=["speed", "beta"], description="corrected mass flow from the map"
            ),
            "map_pr": OptionalEquation(
                num_eq_sets=1, func=self.map_pr_func, dependents=self.map_dependents,
                elements=["speed", "beta"], description="pressure ratio from the map"
            ),
            "map_eta": OptionalEquation(
                num_eq_sets=1, func=self.map_eta_func, dependents=self.map_dependents,
                elements=["speed", "beta"], description="isentropic efficiency from the map"
            ),
        })
        return parameters

    def _scaling(self):
        """Scale factors of the map from the design point (first call)."""
        if getattr(self, "_scale", None) is None:
            flow, pr, eta = compressor_map()
            i = self.inl[0]
            T_d, p_d, m_d = self._conn_design(i, "T"), self._conn_design(i, "p"), self._conn_design(i, "m")
            pr_d = self._conn_design(self.outl[0], "p") / p_d
            beta_d = design_beta(pr_d)
            flow_d = m_d * np.sqrt(T_d / T_STD) / (p_d / P_STD)
            self._scale = {
                "maps": (flow, pr, eta), "T_d": T_d,
                "flow": flow_d / flow(1, beta_d), "eta": self.eta_s.design / eta(1, beta_d),
            }
        return self._scale

    def corrected_speed(self):
        return self.speed.val_SI * np.sqrt(self._scaling()["T_d"] / self.inl[0].calc_T())

    def map_flow_func(self):
        s = self._scaling()
        flow = s["maps"][0](self.corrected_speed(), self.beta.val_SI)
        return corrected_flow(self.inl[0]) - s["flow"] * flow

    def map_pr_func(self):
        s = self._scaling()
        pr = s["maps"][1](self.corrected_speed(), self.beta.val_SI)
        return self.outl[0].p.val_SI / self.inl[0].p.val_SI - pr

    def map_eta_func(self):
        s = self._scaling()
        eta = s["eta"] * s["maps"][2](self.corrected_speed(), self.beta.val_SI)
        i, o = self.inl[0], self.outl[0]
        h_s = isentropic(
            i.p.val_SI, i.h.val_SI, o.p.val_SI, i.fluid_data, i.mixing_rule, T0=i.T.val_SI, T0_out=o.T.val_SI
        )
        return (h_s - i.h.val_SI) - eta * (o.h.val_SI - i.h.val_SI)

    def map_dependents(self):
        i, o = self.inl[0], self.outl[0]
        return [i.m, i.p, i.h, o.p, o.h, self.speed, self.beta]


class MapTurbine(Turbine):
    """Turbine with the map of Figs. 7 and 8 (CT) or 9 and 10 (PT), see the
    module docs. :code:`map_name` is "CT" or "PT"."""

    map_name = None

    def get_parameters(self):
        parameters = super().get_parameters()
        parameters.update({
            "speed": ComponentParameter(
                min_val=0.2, max_val=1.3, val=1, description="relative mechanical speed", _allows_var=True
            ),
            "map_flow": OptionalEquation(
                num_eq_sets=1, func=self.map_flow_func, dependents=self.map_dependents,
                elements=["speed"], description="corrected mass flow from the map"
            ),
            "map_eta": OptionalEquation(
                num_eq_sets=1, func=self.map_eta_func, dependents=self.map_dependents,
                elements=["speed"], description="isentropic efficiency from the map"
            ),
        })
        return parameters

    def _scaling(self):
        """Scale factors of the map from the design point (first call)."""
        if getattr(self, "_scale", None) is None:
            flow, eta = turbine_map(getattr(map_data, f"{self.map_name}_MAP"))
            i = self.inl[0]
            T_d, p_d, m_d = self._conn_design(i, "T"), self._conn_design(i, "p"), self._conn_design(i, "m")
            pr_d = p_d / self._conn_design(self.outl[0], "p")
            flow_d = m_d * np.sqrt(T_d / T_STD) / (p_d / P_STD)
            self._scale = {
                "maps": (flow, eta), "T_d": T_d,
                "flow": flow_d / flow(1, pr_d), "eta": self.eta_s.design / eta(1, pr_d),
            }
        return self._scale

    def corrected_speed(self):
        return self.speed.val_SI * np.sqrt(self._scaling()["T_d"] / self.inl[0].calc_T())

    def expansion_ratio(self):
        return self.inl[0].p.val_SI / self.outl[0].p.val_SI

    def map_flow_func(self):
        s = self._scaling()
        flow = s["maps"][0](self.corrected_speed(), self.expansion_ratio())
        return corrected_flow(self.inl[0]) - s["flow"] * flow

    def map_eta_func(self):
        s = self._scaling()
        eta = s["eta"] * s["maps"][1](self.corrected_speed(), self.expansion_ratio())
        i, o = self.inl[0], self.outl[0]
        h_s = isentropic(
            i.p.val_SI, i.h.val_SI, o.p.val_SI, i.fluid_data, i.mixing_rule, T0=i.T.val_SI, T0_out=o.T.val_SI
        )
        return (o.h.val_SI - i.h.val_SI) - eta * (h_s - i.h.val_SI)

    def map_dependents(self):
        i, o = self.inl[0], self.outl[0]
        return [i.m, i.p, i.h, o.p, o.h, self.speed]


class CompressorTurbine(MapTurbine):
    map_name = "CT"


class PowerTurbine(MapTurbine):
    map_name = "PT"

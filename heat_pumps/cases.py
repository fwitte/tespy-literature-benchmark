"""Benchmark cases of the ammonia heat pump templates.

A case builds its :code:`ModelTemplate`, solves it and returns the results in
the long format of :code:`tables.py`.
"""
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE.parent))

from benchmark_tools import Case  # noqa: E402

import hp18  # noqa: E402
import hp19  # noqa: E402
import reference_hp18  # noqa: E402
import reference_hp19  # noqa: E402
import reference_hp21  # noqa: E402


class TemplateCase(Case):
    """Case of one heat pump template.

    Subclasses set :code:`model_class` and :code:`reference_module` with
    :code:`case` (the key of the case in the reference module).
    """

    model_class = None
    reference_module = None
    case = None
    kinds = {
        "refrigerant": "connection", "water": "connection", "source": "connection",
        "discharge": "connection", "state": "connection",
        "compressor": "component", "heat_exchanger": "component",
    }

    @property
    def tolerances(self):
        return self.reference_module.TOLERANCES

    def reference_table(self):
        return self.reference_module.reference(self.case)

    def build(self, **parameters):
        self.model = self.model_class()
        self.model.set_parameters(**parameters)
        self.nw = self.model.nw

    def results(self):
        return self.model.results()


class HP21Case(TemplateCase):
    reference_module = reference_hp21
    source = reference_hp21.SOURCE

    @property
    def notes(self):
        return reference_hp21.NOTES + reference_hp21.CASE_NOTES.get(self.case, [])


class HP19ConfigCase(TemplateCase):
    """One configuration at the reference point of Table 3, solved with the
    switching rules of Sec. 2.3."""

    reference_module = reference_hp19
    source = reference_hp19.SOURCE

    @property
    def notes(self):
        return reference_hp19.NOTES + reference_hp19.CASE_NOTES.get(self.case, [])

    @property
    def model_class(self):
        return getattr(hp19, f"HP19Config{self.case}")

    def solve(self):
        solve_with_rules(self, self.model)


def solve_with_rules(case, model):
    """Solve, then apply the switching rules and solve again as long as a
    specification switches.

    A solution that violates the physical checks is accepted as an
    intermediate step only if a switching rule corrects it, e.g. a low-stage
    desuperheater that would heat the refrigerant is switched off. The last
    solution always has to pass the checks.
    """
    for _ in range(5):
        violation = None
        try:
            case.solve_step("design")
        except RuntimeError as error:
            if model.nw.status not in (0, 1):
                raise
            violation = error
        if not model.apply_switching_rules():
            if violation:
                raise violation
            return
    raise RuntimeError("switching rules did not settle")


class HP19MapCase(Case):
    """The 360 points of Fig. 2, each with the configuration the colour of
    its cell marks as the best (6 or 8).

    The points of a configuration are solved one after the other along a
    snake path through the grid (source outlet temperature up and down), so
    that every solve continues from the solution of a similar point. A point
    that fails is repeated with a new network.
    """

    source = reference_hp19.SOURCE
    notes = reference_hp19.MAP_NOTES
    tolerances = reference_hp19.MAP_TOLERANCES

    def reference_table(self):
        return reference_hp19.map_reference()

    def grid(self):
        """Snake path through the cells: (config, (T_return, T_supply), T_source_out)."""
        cells = reference_hp19.FIG2.copy()
        cells["best"] = reference_hp19.best_configuration(cells)
        config = cells.set_index(["supply", "return", "source_out"])["best"]
        path = []
        forward = True
        for supply in cells["supply"].unique():
            for T_ret in cells["return"].unique():
                temperatures = sorted(cells["source_out"].unique(), reverse=not forward)
                path += [(int(config[(supply, T_ret, T_src)]), (T_ret, supply), T_src) for T_src in temperatures]
                forward = not forward
        return path

    def new_model(self, config, T_sink, T_src):
        model = getattr(hp19, f"HP19Config{config}")()
        model.set_parameters(**{"T sink": T_sink, "T source out": T_src})
        model.reset_specifications()
        return model

    def build(self):
        self.points = self.grid()
        self.models = {}
        for n, T_sink, T_src in self.points:
            if n not in self.models:
                self.models[n] = self.new_model(n, T_sink, T_src)
        self.nw = self.models[6].nw
        self.map = {}

    def solve(self):
        for n in self.models:
            path = [(T_sink, T_src) for config, T_sink, T_src in self.points if config == n]
            for i, (T_sink, T_src) in enumerate(path):
                model = self.models[n]
                model.set_parameters(**{"T sink": T_sink, "T source out": T_src})
                model.reset_specifications()
                self.nw = model.nw
                try:
                    solve_with_rules(self, model)
                except Exception:
                    if i == 0:
                        raise
                    model = self.new_model(n, T_sink, T_src)
                    self.models[n] = model
                    self.nw = model.nw
                    try:
                        solve_with_rules(self, model)
                    except Exception:
                        continue
                # the last solve of the switching rules holds the inputs of the cell
                self.input_snapshots[-1][1] = (
                    f"return {T_sink[0]:g}, supply {T_sink[1]:g}, source out {T_src:g} (config {n})"
                )
                self.map[(T_sink, T_src)] = {"COP": model.cop(), "eta_L": model.lorenz_efficiency()}
        self.nw = self.models[6].nw

    def results(self):
        rows = []
        for _, T_sink, T_src in self.points:
            if (T_sink, T_src) not in self.map:
                continue
            T_ret, supply = T_sink
            point = self.map[(T_sink, T_src)]
            rows += [
                ("map", supply, T_ret, T_src, "COP", point["COP"]),
                ("map", supply, T_ret, T_src, "eta_L", point["eta_L"]),
            ]
        columns = reference_hp19.MAP_INDEX + ["value"]
        return pd.DataFrame(rows, columns=columns).set_index(reference_hp19.MAP_INDEX)["value"]

    def size(self):
        return {
            "components": sum(len(m.nw.comps) for m in self.models.values()),
            "connections": sum(len(m.nw.conns) for m in self.models.values()),
            "variables": sum(
                len(m.nw._problem.variables_dict) for m in self.models.values()
                if m.nw._problem is not None
            ),
        }


class HP18Case(TemplateCase):
    """One heat exchanger network of HP-18 with the intermediate temperatures
    of Table 5."""

    reference_module = reference_hp18
    source = reference_hp18.SOURCE

    @property
    def notes(self):
        return reference_hp18.NOTES + reference_hp18.CASE_NOTES.get(self.case, [])

    @property
    def model_class(self):
        return getattr(hp18, f"HP18HEN{self.case}")

    def build(self):
        super().build(T_m=tuple(reference_hp18.TABLE5_UNITS.loc[self.case, "T_m"]))

"""Shared harness of the literature benchmark.

Every case folder holds a :code:`tespy_model.py` with a subclass of
:code:`Case`. Running the model file

1. builds and solves the network, every solution has to pass the physical
   checks,
2. compares the results with the published values of
   :code:`reference_table()` and
3. prints the comparison and writes :code:`results.json` (read by the
   website) next to the model.

A case implements :code:`build()`, optionally :code:`solve()` (default:
one design solve), :code:`reference_table()` (one row per published value,
see the :code:`reference_*.py` modules), :code:`tolerances` and
:code:`results()` (values with the index of the reference table).
"""
import json
import math
import platform
import subprocess
import traceback
from datetime import datetime
from datetime import timezone
from pathlib import Path

import CoolProp
import pint
import tespy
from tespy.components import HeatExchanger
from tespy.networks import Network
from tespy.tools.data_containers import FluidComposition
from tespy.tools.data_containers import _EquationMixin

from report_labels import KINDS
from report_labels import short_names

ROOT = Path(__file__).resolve().parent
# a converged solution whose heat exchangers move heat from cold to hot or
# cross temperatures at their ends is not counted as converged
TTD_MIN = -0.05
# quantities that depend on the property library (reference state, equation
# of state) are kept in the reference tables but not compared: enthalpy,
# entropy, exergy and everything derived from the density
NOT_COMPARED = {
    "h", "dh", "s", "exergy_flow", "exergy_destruction",
    "V_high", "V_low", "V_total", "V_in", "V_out", "volume", "A_nozzle",
}
UREG = pint.UnitRegistry()


def physical_violations(nw):
    """Heat exchangers of a solved network with heat flowing from cold to
    hot or a temperature cross at one of the ends."""
    violations = []
    for comp in nw.comps["object"]:
        if not isinstance(comp, HeatExchanger):
            continue
        if comp.Q.val_SI > 1e-3:
            violations.append(f"{comp.label}: Q={comp.Q.val_SI / 1e3:.1f} kW")
        if abs(comp.Q.val_SI) < 1.0:
            # no heat flow (bypassed exchanger): temperatures may cross
            continue
        for name in ("ttd_u", "ttd_l"):
            value = getattr(comp, name).val_SI
            if value < TTD_MIN:
                violations.append(f"{comp.label}: {name}={value:.2f} K")
    return violations


class Case:
    """Base class of a benchmark case.

    Attributes set by subclasses
    ----------------------------
    title : str
        Title of the report.
    requires : tuple
        Property back ends the case needs besides CoolProp, e.g. "REFPROP".
        Without them the case is skipped and its last results are kept.
    kinds : dict
        What a compared value belongs to ("network", "component" or
        "connection") by table name or by (table, item). Values without an
        entry are looked up among the connection and component labels of
        the network, everything else belongs to the network. A column
        :code:`kind` of the reference table takes precedence.
    modes : dict
        Section ("design" or "offdesign") of the compared values by
        (table, item) or by table name, the website shows them in the
        section of their mode. Values without an entry belong to the design.
    validated : bool
        False for a case that is shown without reference values. It only
        has to converge and pass the physical checks.

    The table :code:`tolerances` has one row per quantity with the columns
    :code:`atol` and :code:`rtol` (rounding of the published value or reading
    accuracy of a figure) and optionally :code:`model_atol`,
    :code:`model_rtol` and :code:`reason` (known model difference): the
    reason is shown as the note of a value whose difference is larger than
    the rounding, but within the model tolerance. The reference table can
    overwrite them per value.
    """

    title = None
    requires = ()
    kinds = {}
    modes = {}
    validated = True
    source = ""
    notes = []

    def __init__(self, folder):
        self.folder = Path(folder)
        self.nw = None
        # [section, point, inputs] per presolve of the case's networks
        self.input_snapshots = []
        self._solve_point = None

    def build(self):
        raise NotImplementedError

    def solve(self):
        self.solve_step("design")

    def solve_step(self, mode, point=None, section=None, nw=None, **kwargs):
        """Solve once and check that the solution is physical.

        :code:`nw` is the network to solve (default: the one of the case).
        :code:`point` names the operating point the solve belongs to and
        :code:`section` the section of the website (default: the solve
        mode). Of a section with named points, the inputs of the last solve
        of every point are shown, solves without a name are helper solves.
        Of a section without named points, the inputs of its last solve are
        shown.
        """
        kwargs.setdefault("print_results", False)
        nw = nw or self.nw
        self._solve_point = (section or mode, point)
        try:
            nw.presolve(mode, **{
                k: kwargs.pop(k) for k in ("init_path", "design_path")
                if k in kwargs
            })
        finally:
            self._solve_point = None
        nw.solve_continue(**kwargs)
        if nw.status not in (0, 1):
            raise RuntimeError(f"solve ({mode}) ended with status {nw.status}")
        violations = physical_violations(nw)
        if violations:
            raise RuntimeError(f"converged to a non-physical state: {'; '.join(violations[:3])}")

    def reference_table(self):
        raise NotImplementedError

    def results(self):
        raise NotImplementedError

    def size(self):
        nw = self.nw
        problem = nw._problem
        return {
            "components": len(nw.comps),
            "connections": len(nw.conns),
            "variables": len(problem.variables_dict) if problem else None,
        }


def _unit(name):
    if not name or name == "dimensionless":
        return ""
    return f"{UREG.Unit(name):~}".replace(" ", "")


def _specification(label, cls, name, container):
    """One set parameter: value or text, unit and description."""
    row = {"class": cls, "label": label, "parameter": name, "value": None, "text": "", "unit": "",
           "description": getattr(container, "description", "") or ""}
    if type(container).__name__ == "ReferenceEquation":
        ref = container.ref
        sign = "+" if ref.delta >= 0 else "-"
        row["parameter"] = name.removesuffix("_ref")
        row["text"] = f"{ref.factor:g} · {ref.obj.label} {sign} {abs(ref.delta):g}"
        return row
    value = getattr(container, "val", None)
    if isinstance(value, str):
        row["text"] = value
    elif isinstance(value, dict):
        row["text"] = ", ".join(f"{fluid} {fraction:g}" for fluid, fraction in sorted(value.items()) if fraction)
    elif isinstance(value, bool) or value is None or not isinstance(value, (int, float)):
        row["text"] = "active"
    elif math.isfinite(value):
        row["value"] = float(value)
        row["unit"] = _unit(getattr(container, "_unit", None))
    else:
        row["text"] = "active"
    return row


def _is_input(container):
    """A set parameter that invokes an equation, or a fluid composition;
    configuration without an equation (number of ports, options) is no
    input of the model."""
    return (
        isinstance(container, (_EquationMixin, FluidComposition))
        and getattr(container, "is_set", False) and not getattr(container, "is_var", False)
    )


def specifications(nw):
    """All parameters the user set on the components, connections and
    user defined equations of a network that invoke an equation."""
    rows = []
    for comp in nw.comps["object"]:
        for name, container in comp.parameters.items():
            if _is_input(container):
                rows.append(_specification(comp.label, type(comp).__name__, name, container))
    for conn in nw.conns["object"]:
        containers = {**getattr(conn, "property_data", {}), **conn.parameters}
        for name, container in containers.items():
            if _is_input(container):
                rows.append(_specification(conn.label, type(conn).__name__, name, container))
    for label, ude in nw.user_defined_eq.items():
        values = _ude_values(ude.params)
        if not values:
            values = {"": None}
        for name, value in values.items():
            rows.append({"class": "UserDefinedEquation", "label": label, "parameter": name, "value": value,
                         "text": "active" if value is None else "", "unit": "", "description": ""})
    return rows


def _ude_values(params):
    """Numbers among the parameters of a user defined equation, the entries
    of a dict parameter by their key; objects and placeholders are left
    out."""
    values = {}
    for name, value in (params or {}).items():
        entries = value.items() if isinstance(value, dict) else [(name, value)]
        for key, number in entries:
            if isinstance(number, (int, float)) and not isinstance(number, bool) and math.isfinite(number):
                values[str(key)] = float(number)
    return values


def _shown(row):
    return row["value"] if row["value"] is not None else row["text"]


def summarize_inputs(snapshots):
    """Inputs per section: the points (the last solve of every named point,
    or the last solve if no point is named), the inputs that are the same at
    all points and, per point, the inputs that change or are not set at all
    points (None)."""
    inputs = {}
    for section in dict.fromkeys(section for section, _, _ in snapshots):
        solves = [(point, rows) for s, point, rows in snapshots if s == section]
        points = {}
        for point, rows in solves:
            if point is not None:
                points.pop(point, None)
                points[point] = rows
        if not points:
            points = {None: solves[-1][1]}
        maps = [{(r["class"], r["label"], r["parameter"]): r for r in rows} for rows in points.values()]
        keys = list(dict.fromkeys(k for m in maps for k in m))
        meta = ("class", "label", "parameter", "unit", "description")
        constant, changing = [], []
        for k in keys:
            present = [m.get(k) for m in maps]
            sample = next(r for r in present if r is not None)
            entry = {name: sample[name] for name in meta}
            if all(r is not None for r in present) and len({_shown(r) for r in present}) == 1:
                entry["value"], entry["text"] = sample["value"], sample["text"]
                constant.append(entry)
            else:
                entry["values"] = [None if r is None else _shown(r) for r in present]
                changing.append(entry)
        inputs[section] = {
            "points": [p for p in points if p is not None], "rows": constant, "changing": changing,
        }
    return inputs


def _solve(case):
    record = {"converged": False, "error": None, "traceback": None, "inputs": {}}
    presolve = Network.presolve
    snapshots = case.input_snapshots

    def presolve_and_record(nw, mode, *args, **kwargs):
        result = presolve(nw, mode, *args, **kwargs)
        if nw is case.nw or case._solve_point:
            section, point = case._solve_point or (mode, None)
            snapshots.append([section, point, specifications(nw)])
        return result

    Network.presolve = presolve_and_record
    try:
        case.build()
        case.solve()
        record["converged"] = True
    except Exception as e:  # noqa: BLE001 - every failure is a result
        record["error"] = f"{type(e).__name__}: {e}".splitlines()[0][:200]
        record["traceback"] = traceback.format_exc()
    finally:
        Network.presolve = presolve
    record["inputs"] = summarize_inputs(snapshots)
    record["network_status"] = getattr(case.nw, "status", None)
    return record


def _tolerance(ref, tol, name, default=0.0):
    """Tolerance of a reference row: its own column, else the one of its
    quantity, else the default."""
    for source in (ref, tol):
        value = source.get(name, math.nan)
        if not math.isnan(value):
            return float(value)
    return default


def _number(value):
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return None
    return float(value)


def kind(case, key, ref):
    """What a compared value belongs to, see :code:`Case.kinds`."""
    explicit = ref.get("kind")
    if isinstance(explicit, str) and explicit:
        return explicit
    table = str(key[0])
    item = str(key[-2]) if len(key) > 2 else ""
    if (table, item) in case.kinds:
        return case.kinds[(table, item)]
    if table in case.kinds:
        return case.kinds[table]
    if item in case.nw.conns.index:
        return "connection"
    if item in case.nw.comps.index:
        return "component"
    return "network"


def _limits(ref, tol):
    """Rounding and model tolerance of a reference row: atol, rtol,
    model_atol, model_rtol."""
    atol, rtol = _tolerance(ref, tol, "atol"), _tolerance(ref, tol, "rtol")
    return atol, rtol, _tolerance(ref, tol, "model_atol", atol), _tolerance(ref, tol, "model_rtol", rtol)


def compare(case):
    """Compare the results of a case with its reference table, one row per
    published value."""
    reference = case.reference_table()
    tolerances = case.tolerances
    results = case.results()
    rows = []
    for key, ref in reference.iterrows():
        # the quantity is the last index level, unit 0 is the whole plant
        quantity = key[-1]
        if quantity in NOT_COMPARED:
            continue
        # a vapour quality of 0 or 1 only says the state is saturated or
        # outside the two-phase region, it is compared inside only
        if quantity == "x" and not 0 < float(ref["value"]) < 1:
            continue
        tol = tolerances.loc[quantity]
        atol, rtol, model_atol, model_rtol = _limits(ref, tol)
        row = {
            "key": {str(level): str(part) for level, part in zip(reference.index.names, key)},
            "name": " ".join(str(part) for part in key if str(part) != "0"),
            "reference": float(ref["value"]), "unit": ref["unit_of_measure"],
            "source": ref["source"], "note": ref["note"],
            "atol": atol, "rtol": rtol,
            "kind": kind(case, key, ref),
            "mode": case.modes.get(
                tuple(str(part) for part in key[:2]), case.modes.get(str(key[0]), "design")
            ),
        }
        value = _number(results.get(key))
        if value is None:
            row.update({"tespy": None, "diff": None})
            rows.append(row)
            continue
        diff = value - row["reference"]
        scale = abs(row["reference"])
        # the reason of the quantity explains a difference up to the model tolerance only
        if atol + rtol * scale < abs(diff) <= model_atol + model_rtol * scale:
            row["note"] = row["note"] or tol.get("reason", "")
        row.update({"tespy": value, "diff": diff})
        rows.append(row)
    return rows


def available(back_end):
    """Whether CoolProp can reach a property back end."""
    try:
        CoolProp.CoolProp.PropsSI("Tcrit", f"{back_end}::Water")
    except ValueError:
        return False
    return True


def versions():
    """Versions of the software the results were computed with, for a TESPy
    source checkout with its commit."""
    tespy_dir = Path(tespy.__file__).resolve().parent
    commit = None
    if "site-packages" not in tespy_dir.parts:
        try:
            commit = subprocess.run(
                ["git", "-C", str(tespy_dir), "rev-parse", "--short", "HEAD"],
                capture_output=True, text=True, check=True
            ).stdout.strip()
        except (OSError, subprocess.CalledProcessError):
            pass
    return {
        "tespy": tespy.__version__, "tespy_commit": commit,
        "CoolProp": CoolProp.__version__, "python": platform.python_version(),
    }


def _fmt(value):
    if value is None:
        return "-"
    if isinstance(value, float):
        if value == 0 or (1e-3 <= abs(value) < 1e5):
            return f"{value:.4g}" if abs(value) < 10 else f"{value:.5g}"
        return f"{value:.4g}"
    return str(value)


def report(result):
    """Comparison of a case as text for the terminal."""
    lines = [
        f"# {result['title']}", "",
        f"Source: {result['source']}", "",
    ]
    if result["error"]:
        lines += ["## Error", "", "```", result["traceback"].strip(), "```", ""]
    if result["rows"]:
        lines += ["## Results", ""]
        named = list(zip(result["rows"], short_names(result["rows"])))
        for kind, title in KINDS.items():
            group = [(r, name) for r, name in named if r.get("kind", "network") == kind]
            if not group:
                continue
            lines += [
                f"### {title}", "",
                "| value | unit | reference | TESPy | diff | source | note |",
                "|---|---|---:|---:|---:|---|---|",
            ]
            for r, name in group:
                lines.append(
                    f"| {name} | {r['unit']} | {_fmt(r['reference'])} | {_fmt(r['tespy'])} | "
                    f"{_fmt(r['diff'])} | {r['source']} | {r['note']} |"
                )
            lines.append("")
    if result["extra"]:
        lines += [result["extra"], ""]
    if result["notes"]:
        lines += ["## Notes", ""] + [f"- {n}" for n in result["notes"]] + [""]
    return "\n".join(lines)


def run(case_cls, model_file):
    """Run a case and write its results, returns False if it did not converge."""
    folder = Path(model_file).resolve().parent
    missing = [back_end for back_end in case_cls.requires if not available(back_end)]
    if missing:
        print(f"skipped: needs {', '.join(missing)}, the last results are kept")
        return True
    case = case_cls(folder)
    record = _solve(case)
    rows = compare(case) if record["converged"] else []
    # a value that is met exactly is most likely an input and does not belong to the reference table
    inputs = [row["name"] for row in rows if row["diff"] is not None and abs(row["diff"]) <= 1e-9 * abs(row["reference"])]
    extra = []
    if record["converged"] and hasattr(case, "report_lines"):
        extra = case.report_lines()
    result = {
        "name": folder.name, "family": folder.parent.name,
        "title": case_cls.title or folder.name,
        "source": case.source, "notes": list(case.notes),
        "converged": record["converged"], "validated": case.validated,
        "size": case.size() if record["converged"] else None,
        "error": record["error"], "traceback": record["traceback"],
        "extra": "\n".join(extra),
        "inputs": record["inputs"],
        "rows": rows,
        "versions": versions(),
        "date": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    print(report(result))
    if inputs:
        print(f"Values equal to the reference, inputs? {', '.join(inputs)}")
    with open(folder / "results.json", "w") as f:
        json.dump(result, f, indent=1, ensure_ascii=False)
    return record["converged"]

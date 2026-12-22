"""Sphinx extension that shows the benchmark results on the website.

The pages are written by hand, the directives read the results of the cases
(:code:`<family>/<case>/results.json`) at build time:

- :code:`benchmark-overview`: table of all model families, by category,
- :code:`benchmark-families <category>`: table of the families of a category,
- :code:`benchmark-cases <page>`: table of the cases of a family page,
- :code:`benchmark-flowsheets <page>`: the flowsheets of a family page,
- :code:`benchmark-case <folder>/<case>`: figures of the publication,
  inputs, sortable tables of the compared values, report and notes of one
  case, in a design and an offdesign section for cases with offdesign
  solves.

The pages and categories are listed in :code:`families.py`. The figures of
the publications and the flowsheets are written to :code:`_static/gen/` when
the build starts.
"""
import html
import json
import math
import shutil
import sys
from functools import cache
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from docutils import nodes  # noqa: E402
from docutils.statemachine import StringList  # noqa: E402
from sphinx import addnodes  # noqa: E402
from sphinx.util.docutils import SphinxDirective  # noqa: E402
from tespy.plotting.style import get_style  # noqa: E402

DOCS = Path(__file__).resolve().parent.parent
ROOT = DOCS.parent
ASSETS = DOCS / "_static" / "gen"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(DOCS))

from families import CATEGORIES  # noqa: E402
from families import PAGES  # noqa: E402
from report_labels import KINDS  # noqa: E402
from report_labels import short_names  # noqa: E402

PAGE = {page["slug"]: page for page in PAGES}
PAGE_OF = {(page["folder"], case): page for page in PAGES for case in page["cases"]}
CATEGORY_OF = {slug: category["slug"] for category in CATEGORIES for slug in category["pages"]}

# units with an arbitrary zero, no relative difference
OFFSET_UNITS = {"degC"}
# light and dark default styles of TESPy, on the transparent page background
THEMES = {"light": get_style("tespy"), "dark": get_style("tespy-dark")}


def docname(slug):
    """Document of a family page or a category page."""
    if slug in CATEGORY_OF:
        return f"{CATEGORY_OF[slug]}/{slug}"
    return f"{slug}/index"


@cache
def load(folder, case):
    path = ROOT / folder / case / "results.json"
    if not path.exists():
        return None
    with open(path) as f:
        result = json.load(f)
    for row, name in zip(result["rows"], short_names(result["rows"])):
        row["display"] = name
    return result


def fmt(value, digits=4):
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return "-"
    if value == 0:
        return "0"
    if 1e-3 <= abs(value) < 1e5:
        return f"{value:.{digits}g}" if abs(value) < 10 else f"{value:.{digits + 1}g}"
    return f"{value:.{digits}g}"


def relative(row):
    """Difference relative to the reference in %, none for values of a unit
    with an arbitrary zero (temperatures in degC)."""
    if row["diff"] is None or row["reference"] == 0 or row["unit"] in OFFSET_UNITS:
        return None
    return 100 * row["diff"] / abs(row["reference"])


def rounding(row):
    """Rounding as text, percentage points as pp to tell them from a
    relative one in %."""
    parts = []
    if row["atol"]:
        unit = "pp" if row["unit"] == "%" else row["unit"].replace("-", "")
        parts.append(f"±{fmt(row['atol'], 3)} {unit}".strip())
    if row["rtol"]:
        parts.append(f"±{fmt(100 * row['rtol'], 3)} %")
    return " + ".join(parts)


# -- figures, written when the build starts ---------------------------------

def quantity(row):
    return row["key"].get("quantity", row["name"].rsplit(" ", 1)[-1])


def word(row, spec):
    """Word of a key level, :code:`(level, index)`."""
    level, index = spec
    return row["key"][level].split()[index]


def style(ax, colours, x_label, y_label):
    ax.set_facecolor("none")
    ax.set_xlabel(x_label, fontsize=8, color=colours.ink)
    ax.set_ylabel(y_label, fontsize=8, color=colours.ink)
    ax.tick_params(labelsize=7, colors=colours.ink_secondary, length=0)
    ax.grid(color=colours.grid, lw=0.6)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(colours.frame)


def save(fig, stem, theme):
    fig.patch.set_alpha(0)
    fig.tight_layout()
    fig.savefig(ASSETS / f"{stem}_{theme}.svg")
    plt.close(fig)


def sweep_points(rows, spec):
    """Points of a figure of the publication: {series: [(x_ref, y_ref, x_tespy, y_tespy)]}."""
    groups = {}
    for r in rows:
        if "table" in spec and r["key"].get("table") != spec["table"]:
            continue
        point = tuple(v for k, v in r["key"].items() if k not in ("table", "quantity"))
        groups.setdefault(point, {})[quantity(r)] = r
    series = {}
    for values in groups.values():
        y = values.get(spec["y"])
        if y is None:
            continue
        if isinstance(spec["x"], dict):
            x_ref = x_tespy = spec["x"].get(word(y, spec["x_key"]))
            if x_ref is None:
                continue
        elif isinstance(spec["x"], str):
            x = values.get(spec["x"])
            if x is None:
                continue
            x_ref, x_tespy = x["reference"], x["tespy"]
        else:
            x_ref = x_tespy = float(word(y, spec["x"]))
        name = word(y, spec["series"]) if "series" in spec else ""
        order = float(word(y, spec["order"])) if "order" in spec else x_ref
        series.setdefault(name, []).append((order, x_ref, y["reference"], x_tespy, y["tespy"]))
    if "design" in spec:
        x, value = spec["design"], spec["design_input"]
        if value is None:
            y = next(r for r in rows if r["key"]["table"] == "design" and quantity(r) == spec["y"])
            series[""].append((x, x, y["reference"], x, y["tespy"]))
        else:
            series[""].append((x, x, value, x, value))
    return {
        spec.get("series_label", "{}").format(name) if name else "": [p[1:] for p in sorted(series[name])]
        for name in sorted(series, key=lambda n: float(n) if n.replace(".", "", 1).isdigit() else n)
    }


def sweep_plot(rows, spec, stem):
    """A figure of the publication: reference as open markers, TESPy as
    lines, or as filled markers in a parity plot (:code:`parity`) with the
    diagonal."""
    series = sweep_points(rows, spec)
    parity = spec.get("parity", False)
    for theme, colours in THEMES.items():
        fig, ax = plt.subplots(figsize=(8, 3.6) if not parity else (5.2, 4.2))
        palette = colours.categorical
        tespy_handle = (
            Line2D([], [], color=colours.ink_secondary, lw=0, marker="o", label="TESPy") if parity
            else Line2D([], [], color=colours.ink_secondary, lw=2, label="TESPy")
        )
        handles = [
            tespy_handle,
            Line2D([], [], color=colours.ink_secondary, lw=0, marker="o", markerfacecolor="none", label="reference"),
        ]
        if parity:
            values = [v for points in series.values() for p in points for v in (p[0], p[1], p[3]) if v is not None]
            low, high = min(values), max(values)
            pad = 0.05 * (high - low)
            ax.plot([low - pad, high + pad], [low - pad, high + pad], color=colours.frame, lw=0.8, ls="--")
        for i, (label, points) in enumerate(series.items()):
            colour = palette[i % len(palette)]
            x_ref, y_ref, x_tespy, y_tespy = zip(*points)
            y_tespy = [v if v is not None else math.nan for v in y_tespy]
            if parity:
                ax.scatter(x_tespy, y_tespy, s=14, color=colour, lw=0, zorder=4)
            else:
                ax.plot(x_tespy, y_tespy, color=colour, lw=2)
            ax.scatter(x_ref, y_ref, s=34, facecolor="none", edgecolor=colour, lw=1.4, zorder=3)
            if label:
                handles.append(Line2D([], [], color=colour, lw=2, marker="o", markerfacecolor="none", label=label))
        style(ax, colours, spec["x_label"], spec["y_label"])
        box = ax.legend(
            handles=handles, loc="lower left", bbox_to_anchor=(0, 1.0), ncol=6, frameon=False, fontsize=7,
            handletextpad=0.4, columnspacing=1.2,
        )
        for text in box.get_texts():
            text.set_color(colours.ink)
        save(fig, stem, theme)


def case_figures(page, case, result):
    """Figures of the publication of a case: (label, stem, draw)."""
    folder = page["folder"]
    rows = result["rows"]
    figures = []
    for i, spec in enumerate(page.get("figures", {}).get(case, [])):
        facets = [None]
        if "facet" in spec:
            facets = sorted({word(r, spec["facet"]) for r in rows}, key=float)
        for j, facet in enumerate(facets):
            subset = rows if facet is None else [r for r in rows if word(r, spec["facet"]) == facet]
            figures.append((
                spec["title"].format(facet), f"{folder}_{case}_figure{i}_{j}",
                lambda stem, subset=subset, spec=spec: sweep_plot(subset, spec, stem),
            ))
    return figures


def write_figures(app):
    if ASSETS.exists():
        shutil.rmtree(ASSETS)
    ASSETS.mkdir(parents=True)
    for page in PAGES:
        folder = page["folder"]
        for case in page["cases"]:
            result = load(folder, case)
            if result:
                for _, stem, draw in case_figures(page, case, result):
                    draw(stem)
        for stem, _ in page["flowsheets"]:
            light = ROOT / folder / f"flowsheet_{stem}.svg"
            dark = ROOT / folder / f"flowsheet_{stem}_darkmode.svg"
            if light.exists():
                shutil.copy(light, ASSETS / f"flowsheet_{folder}_{stem}_light.svg")
                shutil.copy(dark if dark.exists() else light, ASSETS / f"flowsheet_{folder}_{stem}_dark.svg")


def check_families(app):
    listed = [slug for category in CATEGORIES for slug in category["pages"]]
    missing = set(PAGE) - set(listed)
    if missing or len(listed) != len(set(listed)):
        raise ValueError(f"every page must be in exactly one category in families.py, check: {sorted(missing)}")


# -- docutils helpers -------------------------------------------------------

def text_cell(content, classes=()):
    entry = nodes.entry(classes=list(classes))
    if isinstance(content, nodes.Node):
        entry += nodes.paragraph("", "", content)
    else:
        entry += nodes.paragraph(text=str(content))
    return entry


def table(header, rows, classes=("bm-table",)):
    """Table of rows, each a (cells, row classes) pair."""
    tbl = nodes.table(classes=list(classes) + ["colwidths-auto"])
    group = nodes.tgroup(cols=len(header))
    tbl += group
    group += [nodes.colspec(colwidth=1) for _ in header]
    head = nodes.thead()
    head += nodes.row("", *[text_cell(h) for h in header])
    group += head
    body = nodes.tbody()
    for cells, row_classes in rows:
        body += nodes.row("", *cells, classes=list(row_classes))
    group += body
    return tbl


class BenchmarkDirective(SphinxDirective):

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # otherwise an incremental build keeps pages made with old code
        for path in (Path(__file__), DOCS / "families.py", ROOT / "report_labels.py"):
            self.env.note_dependency(str(path))

    def load(self, folder, case):
        self.env.note_dependency(str(ROOT / folder / case / "results.json"))
        return load(folder, case)

    def source_code(self, folder, case):
        """Paragraph with the model folder and the script of the case, as
        links into the repository once :code:`benchmark_repository` is set."""
        repository = self.config.benchmark_repository.rstrip("/")
        branch = self.config.benchmark_branch
        para = nodes.paragraph(classes=["bm-source"])
        para += nodes.Text("Source code: ")
        for i, (path, kind, label) in enumerate((
            (f"{folder}/", "tree", "model"),
            (f"{folder}/{case}/tespy_model.py", "blob", "case"),
        )):
            if i:
                para += nodes.Text(", ")
            literal = nodes.literal(text=path)
            if repository:
                ref = nodes.reference("", "", refuri=f"{repository}/{kind}/{branch}/{path.rstrip('/')}")
                ref += literal
                para += ref
            else:
                para += literal
            para += nodes.Text(f" ({label})")
        return para

    def static(self, name):
        """URL of a file in _static/gen from the current page."""
        return "../" * self.env.docname.count("/") + f"_static/gen/{name}"

    def themed_image(self, stem, alt):
        alt = html.escape(alt)
        return (
            f'<img class="only-light" src="{self.static(stem)}_light.svg" alt="{alt}">'
            f'<img class="only-dark" src="{self.static(stem)}_dark.svg" alt="{alt}">'
        )

    def tabs(self, name, figures):
        """Figures behind tabs, the first one shown."""
        parts = []
        for i, (label, stem, _) in enumerate(figures):
            tab = f"bm-tab-{name}-{i}"
            checked = " checked" if i == 0 else ""
            parts.append(
                f'<input type="radio" name="bm-tab-{name}" id="{tab}"{checked}>'
                f'<label for="{tab}">{html.escape(label)}</label>'
                f'<div class="bm-panel">{self.themed_image(stem, label)}</div>'
            )
        return f'<div class="bm-tabs">{"".join(parts)}</div>'

    def doc_link(self, target, text=None):
        xref = addnodes.pending_xref(
            "", refdomain="std", reftype="doc", reftarget=f"/{target}", refexplicit=text is not None,
            refdoc=self.env.docname, refwarn=True,
        )
        xref += nodes.inline(text=text or target)
        return xref

    def parse_markdown(self, text):
        container = nodes.container()
        self.state.nested_parse(StringList(text.splitlines()), self.content_offset, container)
        return container.children


# -- family tables ----------------------------------------------------------

def families_table(directive, categories):
    rows = []
    for category in categories:
        if len(categories) > 1:
            cell = text_cell(directive.doc_link(f"{category['slug']}/index"))
            cell["morecols"] = 1
            rows.append(([cell], ["bm-category"]))
        for slug in category["pages"]:
            page = PAGE[slug]
            cells = [text_cell(directive.doc_link(docname(slug))), text_cell(page["publication"])]
            rows.append((cells, []))
    return table(["model family", "publication"], rows, ("bm-table", "bm-summary"))


class Overview(BenchmarkDirective):
    """All model families, with a heading row per category, and the
    versions of the last run."""

    def run(self):
        out = [families_table(self, CATEGORIES)]
        found = [r for page in PAGES for r in (self.load(page["folder"], c) for c in page["cases"]) if r]
        if found:
            latest = max(found, key=lambda r: r["date"])
            v = latest["versions"]
            commit = f" (commit {v['tespy_commit']})" if v.get("tespy_commit") else ""
            out.append(nodes.paragraph(text=(
                f"Last run {latest['date'][:10]} with TESPy {v['tespy']}{commit}, CoolProp {v['CoolProp']}, "
                f"Python {v['python']}."
            )))
        return out


class Families(BenchmarkDirective):
    """The model families of one category."""

    required_arguments = 1

    def run(self):
        category = next(c for c in CATEGORIES if c["slug"] == self.arguments[0])
        return [families_table(self, [category])]


class Cases(BenchmarkDirective):
    """Table of the cases of a family page."""

    required_arguments = 1

    def run(self):
        page = PAGE[self.arguments[0]]
        rows = []
        for case in page["cases"]:
            res = self.load(page["folder"], case)
            link = addnodes.pending_xref(
                "", refdomain="std", reftype="ref", reftarget=f"case-{case}", refexplicit=True,
                refdoc=self.env.docname, refwarn=True,
            )
            link += nodes.inline(text=res["title"] if res else case)
            rows.append(([text_cell(link), text_cell(nodes.literal(text=f"{page['folder']}/{case}"))], []))
        return [table(["case", "folder"], rows, ("bm-table", "bm-summary"))]


class Flowsheets(BenchmarkDirective):
    """Flowsheets of a family page side by side: all of them, or the ones
    named after the page."""

    required_arguments = 1
    optional_arguments = 20

    def run(self):
        page = PAGE[self.arguments[0]]
        folder = page["folder"]
        captions = dict(page["flowsheets"])
        stems = self.arguments[1:] or list(captions)
        unknown = [stem for stem in stems if stem not in captions]
        if unknown:
            raise self.error(f"flowsheets not listed in families.py for {page['slug']}: {', '.join(unknown)}")
        figures = [
            f'<figure class="bm-flowsheet">{self.themed_image(f"flowsheet_{folder}_{stem}", captions[stem])}'
            f"<figcaption>{html.escape(captions[stem])}</figcaption></figure>"
            for stem in stems
            if (ROOT / folder / f"flowsheet_{stem}.svg").exists()
        ]
        return [nodes.raw("", f'<div class="bm-gallery">{"".join(figures)}</div>', format="html")]


# -- case section -----------------------------------------------------------

MODE_TITLES = {"design": "Design", "offdesign": "Offdesign"}
VALUE_HEAD = ["label", "kind", "parameter", "unit", "reference", "TESPy", "difference", "rel. diff.",
              "rounding", "source", "note"]
INPUT_HEAD = ["class", "label", "parameter", "value", "unit"]


def esc(text):
    return html.escape(str(text))


def td(content, value=None, cls=""):
    """Cell with escaped-by-the-caller html, :code:`value` is the number the
    column sorts by."""
    attrs = f' class="{cls}"' if cls else ""
    if value is not None:
        attrs += f' data-v="{value if math.isfinite(value) else 1e300}"'
    return f"<td{attrs}>{content}</td>"


def html_table(head, body, table_id=None, cls=""):
    attrs = f' id="{table_id}"' if table_id else ""
    return (
        f'<div class="bm-scroll"><table{attrs} class="bm-table bm-sortable {cls}">'
        f'<thead><tr>{"".join(f"<th>{esc(h)}</th>" for h in head)}</tr></thead>'
        f'<tbody>{"".join(body)}</tbody></table></div>'
    )


def value_row(r):
    rel = relative(r)
    cells = [
        td(esc(r["display"].removesuffix(f" {quantity(r)}") or r["display"])),
        td(esc(KINDS[r.get("kind", "network")])),
        td(esc(quantity(r))), td(esc(r["unit"])),
        td(fmt(r["reference"]), r["reference"], "num"),
        td(fmt(r["tespy"]), r["tespy"], "num"),
        td(fmt(r["diff"], 3), r["diff"], "num"),
        td("-" if rel is None else f"{rel:+.2f} %", None if rel is None else abs(rel), "num"),
        td(esc(rounding(r) or "exact")), td(esc(r["source"])), td(esc(r["note"]), cls="note"),
    ]
    return f"<tr>{''.join(cells)}</tr>"


def values_block(table_id, rows):
    """Text filter and the sortable table of compared values."""
    if not rows:
        return '<p class="bm-muted">No published values for this mode.</p>'
    toolbar = (
        f'<div class="bm-toolbar" data-target="{table_id}">'
        '<input type="search" placeholder="filter values" aria-label="filter values">'
        '<span class="bm-shown"></span></div>'
    )
    table = html_table(VALUE_HEAD, [value_row(r) for r in rows], table_id)
    return collapsible(f"Compared values ({len(rows)})", f"{toolbar}{table}")


def input_value(value):
    """Cell of an input value: a number, a text or not set (None)."""
    if value is None:
        return td("-", cls="num")
    if isinstance(value, str):
        return td(esc(value), cls="num")
    return td(esc(fmt(value)), value, "num")


def input_cells(entry):
    return (
        td(esc(entry["class"])) + td(esc(entry["label"]))
        + td(f'<span title="{esc(entry["description"])}">{esc(entry["parameter"])}</span>')
    )


def by_class(entries):
    return sorted(entries, key=lambda e: e["class"])


def collapsible(title, content):
    return f'<details class="bm-block"><summary>{esc(title)}</summary>{content}</details>'


def inputs_table(section, text=""):
    """Inputs of a section. With several points: the inputs that are the
    same at all points, and per point the inputs that change."""
    body = [
        f"<tr>{input_cells(e)}{input_value(e['value'] if e['value'] is not None else e['text'])}"
        f"{td(esc(e['unit']))}</tr>"
        for e in by_class(section["rows"])
    ]
    points, changing = section["points"], by_class(section["changing"])
    if len(points) < 2:
        return collapsible(f"Inputs ({len(body)})", text + html_table(INPUT_HEAD, body, cls="bm-inputs"))
    head = ["point"] + [
        f"{e['label']} {e['parameter']}" + (f" ({e['unit']})" if e["unit"] else "") for e in changing
    ]
    per_point = [
        f"<tr>{td(esc(point))}{''.join(input_value(e['values'][i]) for e in changing)}</tr>"
        for i, point in enumerate(points)
    ]
    return (
        text
        + collapsible(
            f"Inputs, the same at all {len(points)} points ({len(body)})",
            html_table(INPUT_HEAD, body, cls="bm-inputs"),
        )
        + collapsible(
            f"Inputs per point ({len(changing)} changing)", html_table(head, per_point, cls="bm-inputs bm-points"),
        )
    )


class Case(BenchmarkDirective):
    """Everything of one case below its heading: facts, the figures of the
    publication, inputs and compared values (per solve mode for cases with
    offdesign solves), the report of the case and its notes."""

    required_arguments = 1

    def run(self):
        folder, case = self.arguments[0].split("/")
        result = self.load(folder, case)
        if result is None:
            return [nodes.paragraph(text="Not run yet.")]
        out = [self.source_code(folder, case)]
        if result["error"]:
            out.append(nodes.paragraph(text=result["error"], classes=["bm-error"]))
            out.append(nodes.raw("", (
                "<details><summary>Traceback</summary>"
                f"<pre>{html.escape(result['traceback'] or '')}</pre></details>"
            ), format="html"))
        if not result["validated"]:
            out.append(nodes.paragraph(
                text="The publication gives no values to compare with, the results of the model are shown."
            ))
        out.append(nodes.raw("", self.body(folder, case, result), format="html"))
        if result["extra"]:
            # headings of the report become bold paragraphs, the page owns the headings
            lines = [
                f"**{line.lstrip('#').strip()}**" if line.startswith("#") else line
                for line in result["extra"].splitlines()
            ]
            out += self.parse_markdown("\n".join(lines))
        if result["notes"]:
            out += self.parse_markdown("**Notes**\n\n" + "\n".join(f"- {n}" for n in result["notes"]))
        return out

    def body(self, folder, case, result):
        uid = f"{folder}-{case}"
        parts = []
        figures = case_figures(PAGE_OF[folder, case], case, result)
        if figures:
            parts += ['<p class="bm-h">Figures of the publication</p>', self.tabs(uid, figures)]
        inputs = result.get("inputs") or {}
        rows = {mode: [r for r in result["rows"] if r.get("mode", "design") == mode] for mode in MODE_TITLES}
        if "offdesign" not in inputs and not rows["offdesign"]:
            if "design" in inputs:
                parts.append(inputs_table(inputs["design"]))
            if result["rows"]:
                parts.append(values_block(f"val-{uid}", rows["design"]))
            return "".join(parts)
        design, offdesign = inputs.get("design"), inputs.get("offdesign")
        parts.append('<h3 class="bm-mode">Design</h3>')
        if design:
            parts.append(inputs_table(design))
        parts += [values_block(f"val-{uid}-design", rows["design"]), '<h3 class="bm-mode">Offdesign</h3>']
        if offdesign:
            n = len(offdesign["points"]) or 1
            parts.append(inputs_table(offdesign, f"<p>{n} offdesign point{'s' if n > 1 else ''} from the design above.</p>"))
        parts.append(values_block(f"val-{uid}-offdesign", rows["offdesign"]))
        return "".join(parts)


def setup(app):
    # e.g. "https://github.com/<owner>/<repo>", the source code lines show plain paths while it is empty
    app.add_config_value("benchmark_repository", "", "env")
    app.add_config_value("benchmark_branch", "main", "env")
    app.connect("builder-inited", check_families)
    app.connect("builder-inited", write_figures)
    app.add_directive("benchmark-overview", Overview)
    app.add_directive("benchmark-families", Families)
    app.add_directive("benchmark-cases", Cases)
    app.add_directive("benchmark-flowsheets", Flowsheets)
    app.add_directive("benchmark-case", Case)
    app.add_js_file("bm-tables.js")
    return {"parallel_read_safe": True, "parallel_write_safe": True}

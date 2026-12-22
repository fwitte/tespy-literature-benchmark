"""Model families shown on the website.

Every family page :code:`<category>/<slug>.md` is written by hand. This file
lists what the directives of :code:`_ext/benchmark_site.py` need: the folder
of a family, its publication (short), its cases in the order of the page, its
flowsheets with a caption, the figures of the publication that sweep cases recreate, and the
categories with their family pages in the order of the
overview table.

A figure is a dict: :code:`title` (tab label), :code:`y` (quantity),
:code:`x` (a quantity, or :code:`(level, index)`, the number at word
:code:`index` of a key level, or a dict of x values by the word at
:code:`x_key`, e.g. the measured value of a parity plot), optionally
:code:`parity` (TESPy as markers and the diagonal), :code:`series` and :code:`facet`
(both :code:`(level, index)`, the facet gives one figure per value),
:code:`order` (:code:`(level, index)`, the order of the points of a line,
default the x value), :code:`table` (only the rows of this table),
:code:`design` (x value of the design point, which closes the curve) with
:code:`design_input` (its y value where it is an input of the model),
:code:`series_label`, :code:`x_label`, :code:`y_label`.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT / "orc"))

from reference_orc import FIG12A  # noqa: E402

# x axes of the parity plots: the measured values the publications plot the
# model results against
# Dawo et al. (2019), Table 6: gross power in kW, working fluid mass flow of
# state 1 in kg/s
KALINA_MEASURED_POWER = {"MP": 2364, "P1": 1678, "P2": 1863, "P3": 2035, "P4": 1260}
KALINA_MEASURED_MASS_FLOW = {"MP": 29.21, "P4": 14.36}
# Dickes et al. (2017), Fig. 12a: measured thermal efficiency in % per point
ORC_MEASURED_EFFICIENCY = {str(point): value for point, value in FIG12A["measured"].items()}
KALINA_FIGURES = [
    {"title": "Fig. 8 gross power", "table": "power", "y": "P", "x": KALINA_MEASURED_POWER,
     "x_key": ("point", 0), "parity": True, "x_label": "measured gross power in kW",
     "y_label": "model gross power in kW"},
    {"title": "Fig. 8 mass flow", "table": "state", "y": "m", "x": KALINA_MEASURED_MASS_FLOW,
     "x_key": ("point", 0), "parity": True, "x_label": "measured working fluid mass flow in kg/s",
     "y_label": "model working fluid mass flow in kg/s"},
]
ORC_FIGURES = [
    {"title": "Fig. 12a", "table": "efficiency", "y": "eta_th", "x": ORC_MEASURED_EFFICIENCY,
     "x_key": ("item", 1), "parity": True, "x_label": "measured thermal efficiency in %",
     "y_label": "model thermal efficiency in %"},
]

PAGES = [
    {
        "slug": "hp21",
        "publication": "Jørgensen et al. (2021)",
        "folder": "heat_pumps",
        "cases": [
            "hp21_c1a", "hp21_c1b", "hp21_c2a", "hp21_c2b", "hp21_c3a", "hp21_c3b", "hp21_c1b_opt_load",
            "hp21_c2a_opt_load", "hp21_c2b_opt_load", "hp21_c3a_opt_load", "hp21_c3b_opt_load",
            "hp21_c1b_opt_target", "hp21_c2a_opt_target", "hp21_c2b_opt_target",
            "hp21_c3a_opt_target", "hp21_c3b_opt_target",
        ],
        "flowsheets": [
            ("unit_hp21_a", "Unit A"),
            ("unit_hp21_b", "Unit B"),
            ("hp21_c3b", "Plant C3B: three units in series"),
        ],
    },
    {
        "slug": "hp19",
        "publication": "Jørgensen et al. (2019)",
        "folder": "heat_pumps",
        "cases": [
            "hp19_config1", "hp19_config2", "hp19_config3", "hp19_config4", "hp19_config5", "hp19_config6",
            "hp19_config7", "hp19_config8", "hp19_map",
        ],
        "figures": {
            "hp19_map": [
                {"title": "Fig. 2 COP, supply {} degC", "facet": ("supply", 0), "x": ("source_out", 0),
                 "y": "COP", "series": ("return", 0), "series_label": "return {} degC",
                 "x_label": "source outlet temperature in degC", "y_label": "best COP"},
                {"title": "Fig. 2 Lorenz efficiency, supply {} degC", "facet": ("supply", 0),
                 "x": ("source_out", 0), "y": "eta_L", "series": ("return", 0), "series_label": "return {} degC",
                 "x_label": "source outlet temperature in degC", "y_label": "Lorenz efficiency in %"},
            ],
        },
        "flowsheets": [
            ("unit_hp19_a", "Unit A"),
            ("unit_hp19_b0", "Unit B0"),
            ("unit_hp19_b", "Unit B"),
            ("hp19_config8", "Configuration 8"),
        ],
    },
    {
        "slug": "hp18",
        "publication": "Jørgensen et al. (2018)",
        "folder": "heat_pumps",
        "cases": [
            "hp18_hen1", "hp18_hen2", "hp18_hen3", "hp18_hen1_opt", "hp18_hen2_opt", "hp18_hen3_opt",
            "hp18_henopt_target",
        ],
        "flowsheets": [
            ("unit_hp18", "Unit with oil-cooled screw compressor"),
            ("hp18_hen1", "Heat exchanger network 1"),
            ("hp18_hen2", "Heat exchanger network 2"),
            ("hp18_hen3", "Heat exchanger network 3"),
        ],
    },
    {
        "slug": "kalina",
        "publication": "Dawo et al. (2019)",
        "folder": "kalina",
        "cases": [
            "kalina_unterhaching_design_point", "kalina_unterhaching_literature",
            "kalina_unterhaching_model4", "kalina_unterhaching_model5",
        ],
        "figures": {
            case: KALINA_FIGURES for case in (
                "kalina_unterhaching_design_point", "kalina_unterhaching_literature",
                "kalina_unterhaching_model4", "kalina_unterhaching_model5",
            )
        },
        "flowsheets": [
            ("unterhaching", "Kalina cycle of the geothermal plant Unterhaching"),
        ],
    },
    {
        "slug": "kalina_double_pressure",
        "publication": "Bahrampoury and Behbahaninia (2017)",
        "folder": "kalina_double_pressure",
        "cases": [
            "kcs11", "kcs111a", "kcs112a", "kcs112b", "kcs11_optima",
        ],
        "flowsheets": [
            ("kcs11", "KCS 11"),
            ("kcs111a", "KCS 111a"),
            ("kcs112a", "KCS 112a"),
            ("kcs112b", "KCS 112b"),
        ],
    },
    {
        "slug": "graz",
        "publication": "Sanz et al. (2005), Mitterrutzner et al. (2022)",
        "folder": "graz",
        "cases": [
            "graz_sanz_design", "graz_mitterrutzner_design", "graz_mitterrutzner_s3",
        ],
        "figures": {
            "graz_mitterrutzner_s3": [
                {"title": f"part load {y}", "x": ("item", 1), "y": y, "x_label": "load in %", "y_label": label}
                for y, label in (
                    ("P_net", "net power in MW"), ("T_HTT_out", "HTT outlet temperature in degC"),
                )
            ],
        },
        "flowsheets": [
            ("graz", "Graz Cycle"),
        ],
    },
    {
        "slug": "ccgt",
        "publication": "Liu and Karimi (2018)",
        "folder": "ccgt",
        "cases": [
            "ccgt_liu_design",
        ],
        "flowsheets": [
            ("ccgt", "Combined cycle"),
        ],
    },
    {
        "slug": "zoder",
        "publication": "Zoder et al. (2018)",
        "folder": "zoder",
        "cases": [
            "zoder_gt", "zoder_ccgt",
        ],
        "figures": {
            "zoder_gt": [
                {"title": "Fig. 6a", "x": "w", "y": "eta", "series": ("item", 1), "series_label": "TIT {} degC",
                 "order": ("item", 3), "x_label": "specific work in kJ/kg", "y_label": "efficiency in %"},
                {"title": "Fig. 6b", "x": "w", "y": "T_exhaust", "series": ("item", 1),
                 "series_label": "TIT {} degC", "order": ("item", 3), "x_label": "specific work in kJ/kg",
                 "y_label": "exhaust temperature in degC"},
            ],
        },
        "flowsheets": [
            ("gas_turbine", "Open cycle gas turbine (Fig. 1)"),
            ("ccgt", "Combined cycle with district heating (Fig. 5)"),
        ],
    },
    {
        "slug": "lm2500",
        "publication": "Haglind and Elmegaard (2009)",
        "folder": "lm2500",
        "cases": [
            "lm2500_simple", "lm2500_complex", "lm2500_simple_maps", "lm2500_complex_maps",
        ],
        "figures": {
            case: [
                {"title": f"{figure} {y}", "x": ("point", 1), "y": y, "table": "part_load", "x_label": "load in %",
                 "y_label": label, "design": 100, "design_input": design_input}
                for figure, y, label, design_input in (
                    ("Fig. 12", "pr", "compressor pressure ratio", 23.54),
                    ("Fig. 13", "m_in", "inlet mass flow in kg/s", 88.4),
                    ("Fig. 14", "eta_th", "thermal efficiency in %", None),
                    ("Fig. 15", "T_exh", "exhaust temperature in degC", None),
                )
            ]
            for case in ("lm2500_simple", "lm2500_complex", "lm2500_simple_maps", "lm2500_complex_maps")
        },
        "flowsheets": [
            ("simple", "Simple model (Fig. 3)"),
            ("complex", "Complex model (Fig. 4)"),
        ],
    },
    {
        "slug": "cgam",
        "publication": "Witte et al. (2022), Hofmann et al. (2022)",
        "folder": "cgam",
        "cases": [
            "cgam_design",
        ],
        "flowsheets": [
            ("cgam", "CGAM plant"),
        ],
    },
    {
        "slug": "segs",
        "publication": "Lippke (1995)",
        "folder": "segs",
        "cases": [
            "segs_lippke_design", "segs_lippke_vp2", "segs_lippke_vp3",
        ],
        "flowsheets": [
            ("segs", "Power block of a 30 MWe SEGS plant"),
        ],
    },
    {
        "slug": "hellisheidi",
        "publication": "Manfrida et al. (2023)",
        "folder": "hellisheidi",
        "cases": [
            "hellisheidi_design",
        ],
        "flowsheets": [
            ("hellisheidi", "Double flash CHP plant Hellisheidi (Fig. 2)"),
        ],
    },
    {
        "slug": "orc",
        "publication": "Dickes et al. (2017)",
        "folder": "orc",
        "cases": [
            "orc_dickes_orc1_csteff", "orc_dickes_orc1_poleff",
        ],
        "figures": {case: ORC_FIGURES for case in ("orc_dickes_orc1_csteff", "orc_dickes_orc1_poleff")},
        "flowsheets": [
            ("orc1", "ORC test rig"),
        ],
    },
    {
        "slug": "orc_kirchstockach",
        "publication": "Heberle et al. (2015)",
        "folder": "orc_kirchstockach",
        "cases": [
            "kirchstockach_design", "kirchstockach_fig6",
        ],
        "figures": {
            "kirchstockach_fig6": [
                {"title": f"Fig. 6 {y}", "x": ("item", 1), "y": y, "x_label": "mass flow m_LHT in kg/s",
                 "y_label": label}
                for y, label in (
                    ("T_C", "T_C in degC"), ("T_F", "T_F in degC"), ("m_LT", "m_LT in kg/s"),
                )
            ],
        },
        "flowsheets": [
            ("kirchstockach", "Double-stage ORC"),
        ],
    },
    {
        "slug": "sco2",
        "publication": "Alfani et al. (2021)",
        "folder": "sco2",
        "cases": [
            "sco2_alfani_design", "sco2_alfani_s3", "sco2_alfani_s5",
        ],
        "figures": {
            case: [
                {"title": f"part load {y}", "x": ("point", 1), "y": y, "x_label": "load in %", "y_label": label}
                for y, label in (
                    ("P_net", "net power in MW"),
                )
            ]
            for case in ("sco2_alfani_s3", "sco2_alfani_s5")
        },
        "flowsheets": [
            ("recuperator_bypass", "Recuperated sCO2 cycle with recuperator bypass"),
        ],
    },
    {
        "slug": "sco2_recompression",
        "publication": "Dyreby (2014)",
        "folder": "sco2_recompression",
        "cases": [
            "sco2_dyreby_simple_32", "sco2_dyreby_simple_50", "sco2_dyreby_recompression_32",
            "sco2_dyreby_recompression_50", "sco2_dyreby_optimal_32", "sco2_dyreby_optimal_40",
            "sco2_dyreby_optimal_50",
        ],
        "flowsheets": [
            ("simple", "Simple recuperated sCO2 cycle"),
            ("recompression", "Recompression sCO2 cycle"),
        ],
    },
    {
        "slug": "sco2_penkuhn",
        "publication": "Penkuhn and Tsatsaronis (2018)",
        "folder": "sco2_penkuhn",
        "cases": [
            "penkuhn_recuperated", "penkuhn_reheating", "penkuhn_recompression",
            "penkuhn_modified_recompression",
        ],
        "flowsheets": [
            ("recuperated", "Recuperated sCO2 cycle (a)"),
            ("reheating", "Reheating sCO2 cycle (b)"),
            ("recompression", "Recompression sCO2 cycle (c)"),
            ("modified_recompression", "Modified recompression sCO2 cycle (d)"),
        ],
    },
    {
        "slug": "ptes",
        "publication": "Guan et al. (2026)",
        "folder": "ptes",
        "cases": [
            "ptes_guan_eq", "ptes_guan_mlc", "ptes_guan_hpr", "ptes_guan_opt",
        ],
        "flowsheets": [
            ("ptes", "Brayton PTES with molten salt and pressurised water storage"),
        ],
    },
    {
        "slug": "trigeneration",
        "publication": "Schifflechner et al. (2023)",
        "folder": "trigeneration",
        "cases": [
            "trigen_orc_standalone", "trigen_orc_heberle", "trigen_chiller_cop", "trigen_chiller_florides",
        ],
        "figures": {
            "trigen_chiller_cop": [
                {"title": "Fig. 4", "x": ("item", 0), "y": "COP", "x_label": "generator temperature in degC",
                 "y_label": "COP"},
            ],
        },
        "flowsheets": [
            ("standalone_orc", "ORC of the paper"),
            ("heberle_orc", "Recuperated ORC of Heberle et al."),
            ("absorption_chiller", "LiBr-water absorption chiller"),
        ],
    },
    {
        "slug": "brayton_heat_pump",
        "publication": "Kabat et al. (2025)",
        "folder": "brayton_heat_pump",
        "cases": [
            "brayton_kabat_simple", "brayton_kabat_intercooled_reheated",
        ],
        "flowsheets": [
            ("simple", "Simple recuperated cycle"),
            ("intercooled_reheated", "Intercooled and reheated cycle"),
        ],
    },
    {
        "slug": "co2_hthp",
        "publication": "Steinberg et al. (2025)",
        "folder": "co2_hthp",
        "cases": [
            "co2_hthp_steinberg_versions",
        ],
        "flowsheets": [
            ("version_1", "Version 1"),
            ("version_2", "Version 2"),
            ("version_3", "Version 3"),
        ],
    },
    {
        "slug": "zeotropic_heat_pump",
        "publication": "Zühlsdorf et al. (2017)",
        "folder": "zeotropic_heat_pump",
        "cases": [
            "heat_pump_zuehlsdorf_fluids",
        ],
        "flowsheets": [
            ("heat_pump", "Heat pump"),
        ],
    },
]

CATEGORIES = [
    {
        "slug": "heat-pumps",
        "pages": [
            "hp21", "hp19", "hp18", "zeotropic_heat_pump", "co2_hthp", "brayton_heat_pump",
        ],
    },
    {
        "slug": "orc-kalina",
        "pages": [
            "orc", "orc_kirchstockach", "kalina", "kalina_double_pressure", "trigeneration",
        ],
    },
    {
        "slug": "steam-power",
        "pages": [
            "ccgt", "zoder", "lm2500", "cgam", "segs", "hellisheidi",
        ],
    },
    {
        "slug": "sco2-cycles",
        "pages": [
            "sco2_recompression", "sco2_penkuhn", "sco2",
        ],
    },
    {
        "slug": "oxy-fuel",
        "pages": [
            "graz",
        ],
    },
    {
        "slug": "energy-storage",
        "pages": [
            "ptes",
        ],
    },
]

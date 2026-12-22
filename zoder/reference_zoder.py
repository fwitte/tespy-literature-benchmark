"""Reference of the Zoder benchmark: the gas turbine maps of Fig. 6 and the
heating value of the fuel (Table 1) of Zoder et al. (2018)."""
import pandas as pd

SOURCE = (
    "M. Zoder, J. Balke, M. Hofmann, G. Tsatsaronis (2018), Simulation and "
    "exergy analysis of energy conversion processes using a free and open-source "
    "framework - Python-based object-oriented programming for gas- and steam "
    "turbine cycles, Energies 11, 2609, doi:10.3390/en11102609"
)
INDEX = ["table", "item", "quantity"]
UNITS = {"w": "kJ/kg", "eta": "%", "T_exhaust": "degC", "LHV": "MJ/kg"}
FIGURE = "Fig. 6, vertices of the vector graphics"

# vertices of the pressure ratio lines of Fig. 6, one per turbine inlet
# temperature: specific work in kJ/kg (6a and 6b agree within 0.01), net
# efficiency in % (6a), exhaust temperature in degC (6b)
FIG6 = pd.DataFrame([
    (900, 5, 206.52, 24.07, 570.3), (900, 10, 222.99, 30.40, 453.6), (900, 15, 210.22, 32.42, 392.9),
    (900, 20, 191.06, 32.82, 353.0), (900, 25, 170.53, 32.36, 323.8), (900, 30, 150.30, 31.35, 301.0),
    (1000, 5, 244.36, 24.44, 648.1), (1000, 10, 273.99, 31.35, 522.9), (1000, 15, 267.94, 33.99, 457.5),
    (1000, 20, 253.02, 35.08, 414.4), (1000, 25, 235.33, 35.36, 382.7), (1000, 30, 216.95, 35.13, 358.0),
    (1100, 5, 282.78, 24.66, 726.4), (1100, 10, 325.90, 31.96, 592.8), (1100, 15, 326.76, 35.02, 522.8),
    (1100, 20, 316.30, 36.55, 476.6), (1100, 25, 301.79, 37.29, 442.6), (1100, 30, 285.76, 37.57, 416.0),
    (1200, 5, 321.82, 24.78, 805.1), (1200, 10, 378.70, 32.36, 663.4), (1200, 15, 386.67, 35.71, 588.9),
    (1200, 20, 380.83, 37.53, 539.6), (1200, 25, 369.64, 38.59, 503.3), (1200, 30, 356.15, 39.19, 474.8),
    (1300, 5, 361.51, 24.83, 884.3), (1300, 10, 432.46, 32.60, 734.5), (1300, 15, 447.71, 36.17, 655.7),
    (1300, 20, 446.66, 38.21, 603.3), (1300, 25, 438.98, 39.49, 564.8), (1300, 30, 428.24, 40.32, 534.5),
    (1400, 5, 401.85, 24.82, 963.9), (1400, 10, 487.16, 32.75, 806.3), (1400, 15, 509.85, 36.46, 723.1),
    (1400, 20, 513.63, 38.66, 667.8), (1400, 25, 509.47, 40.10, 627.0), (1400, 30, 501.40, 41.08, 595.0),
], columns=["TIT", "pr", "w", "eta", "T_exhaust"]).set_index(["TIT", "pr"])

# at 1400 degC and pressure ratio 5 the combustion chamber outlet at lambda
# 1.9 is colder than the turbine inlet, the cooling air flow is negative
EXCLUDED_POINTS = [(1400, 5)]

# lower heating value of the fuel in MJ/kg, Table 1
LHV = 39.89

# reading accuracy of the vector graphics (line positions to about 0.01 pt,
# 1 pt is 2.4 kJ/kg, 0.14 % or 4.4 K) plus the rounding of the table above.
# The causes of the differences are not known, so no quantity has a model
# tolerance.
TOLERANCES = pd.DataFrame([
    ("w", 0.03, 0.0),
    ("eta", 0.007, 0.0),
    ("T_exhaust", 0.1, 0.0),
    ("LHV", 0.005, 0.0),
], columns=["quantity", "atol", "rtol"]).set_index("quantity")

GT_NOTES = [
    "The reference values are the corner points of the curves in the vector graphics of Fig. 6. TIT is the turbine "
    "inlet temperature after ISO 2314 in degC, pr the compressor pressure ratio.",
    "The specific work is 1.3 to 6.2 % and the efficiency 1.3 to 3.0 % above the paper, most at 900 degC and high "
    "pressure ratios. The cause is not known. Table 1 gives a mechanical and a volumetric efficiency of 0.995 without "
    "saying where they apply, the model applies both to the shaft power of the compressor and of the expander.",
    "Other ways to apply the two efficiencies do not explain the difference over the whole map. Only one of them on "
    "each machine: specific work 2.4 to 10.3 % above the paper. Both on the net shaft power only: 2.4 to 13.2 %. Both "
    "on each machine and again on the net shaft power: 0.3 to 5.2 %. Both squared on each machine: 0.7 to 1.9 % below "
    "the paper, with an efficiency 0.7 to 4.9 % below.",
    "The paper does not say whether the specific work refers to the inlet air or to the exhaust gas. The model uses "
    "the inlet air. This is an indication only: with constant loss factors for compressor and expander, the inlet air "
    "reproduces the curves within 0.7 %, the exhaust gas within 1.9 %.",
    "The exhaust temperature is 0.1 to 0.5 K below the paper, the cause is not known. Real gas mixture properties "
    "(REFPROP) instead of the ideal mixture of the model change it by less than 0.1 K.",
    "The point at 1400 degC and pressure ratio 5 is left out: with the air ratio of 1.9 the combustion chamber outlet "
    "is colder than the turbine inlet, so no cooling air could be added.",
    "In the design point the combustion chamber outlet is 169 K hotter than the turbine inlet. The paper quotes 150 to "
    "200 K from the literature.",
]

CCGT_NOTES = [
    "The paper publishes no stream table and no plant results besides shares of exergy, so there are no values to "
    "compare. The table shows the results of the model.",
]


def reference_gt():
    rows = [
        ("fig6", f"TIT {tit} pr {pr}", quantity, values[quantity], FIGURE, "network")
        for (tit, pr), values in FIG6.iterrows() if (tit, pr) not in EXCLUDED_POINTS
        for quantity in ("w", "eta", "T_exhaust")
    ]
    rows.append(("design", "SC", "LHV", LHV, "Table 1", "component"))
    ref = pd.DataFrame(rows, columns=INDEX + ["value", "source", "kind"])
    ref["unit_of_measure"] = ref["quantity"].map(UNITS)
    ref["note"] = ""
    return ref.set_index(INDEX)[["value", "unit_of_measure", "source", "note", "kind"]]


def reference_ccgt():
    """Empty table, the paper publishes no comparable values."""
    ref = pd.DataFrame(columns=INDEX + ["value", "unit_of_measure", "source", "note", "kind"])
    return ref.set_index(INDEX)

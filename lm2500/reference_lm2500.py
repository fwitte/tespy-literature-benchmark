"""Reference of the LM2500+ benchmark: the design results of Table 2 and the
part-load results of Figs. 12 to 15 of Haglind and Elmegaard (2009)."""
import pandas as pd

SOURCE = (
    "F. Haglind, B. Elmegaard (2009), Methodologies for predicting the "
    "part-load performance of aero-derivative gas turbines, Energy 34, "
    "1484-1492, doi:10.1016/j.energy.2009.06.042"
)
INDEX = ["table", "point", "item", "quantity"]
UNITS = {
    "P_E": "kW", "T_exh": "degC", "eta_th": "%", "TIT": "degC", "m_in": "kg/s", "pr": "-",
}
FIGURES = {"pr": "Fig. 12", "m_in": "Fig. 13", "eta_th": "Fig. 14", "T_exh": "Fig. 15"}

# Table 2, model columns
DESIGN = {
    "simple": {"P_E": 31207, "T_exh": 532.2, "eta_th": 37.70},
    "complex": {"P_E": 31207, "T_exh": 531.8, "eta_th": 37.75, "TIT": 1250},
}

# curves "Simple & CT" and "Complex & CT" of Figs. 12 to 15 at the loads in
# %, read from the vector graphics; None where the dashed line starts above
# the load. Full load is not listed, it repeats the inputs and Table 2.
PART_LOAD_COLUMNS = ["load", "pr", "m_in", "eta_th", "T_exh"]
PART_LOAD = {
    "simple": [
        (10, None, 38.00, 19.75, None),
        (20, 10.48, 47.37, 25.42, 367.0),
        (30, 12.60, 54.57, 28.76, 401.2),
        (40, 14.49, 60.76, 31.03, 428.2),
        (50, 16.19, 66.25, 32.75, 451.1),
        (60, 17.80, 71.33, 34.11, 471.1),
        (70, 19.33, 75.98, 35.25, 488.5),
        (80, 20.78, 80.30, 36.19, 504.1),
        (90, 22.17, 84.42, 36.97, 518.7),
    ],
    "complex": [
        (10, None, 37.86, 19.42, 328.5),
        (20, 10.48, 47.32, 25.19, 371.7),
        (30, 12.61, 54.60, 28.54, 404.6),
        (40, 14.49, 60.77, 30.90, 431.3),
        (50, 16.20, 66.29, 32.69, 453.0),
        (60, 17.81, 71.36, 34.08, 472.4),
        (70, 19.33, 75.99, 35.23, 489.3),
        (80, 20.78, 80.32, 36.16, 504.6),
        (90, 22.17, 84.47, 37.01, 518.8),
    ],
}

# curves "Simple & maps" and "Complex & maps" of Figs. 12 to 15, read from
# the vector graphics; the curves start at 20 % load, None where the dashed
# line starts above the load
MAP_PART_LOAD = {
    "simple": [
        (20, None, 46.59, 21.31, 462.2),
        (30, 12.66, 53.90, 26.52, 450.8),
        (40, 14.39, 59.85, 29.87, 457.7),
        (50, 16.03, 65.42, 32.27, 465.4),
        (60, 17.63, 70.69, 34.00, 477.0),
        (70, 19.12, 75.39, 35.26, 491.6),
        (80, 20.59, 79.81, 36.26, 506.3),
        (90, 22.03, 84.16, 37.05, 520.2),
    ],
    "complex": [
        (20, 10.80, 46.69, 21.18, 467.1),
        (30, 12.69, 53.92, 26.37, 454.2),
        (40, 14.40, 59.86, 29.75, 460.5),
        (50, 16.05, 65.48, 32.20, 467.3),
        (60, 17.64, 70.72, 33.98, 478.2),
        (70, 19.16, 75.37, 35.24, 492.5),
        (80, 20.60, 79.80, 36.26, 506.6),
        (90, 22.05, 84.12, 37.06, 519.7),
    ],
}

HUMIDITY_REASON = (
    "the ambient humidity is not given, at 60 % relative humidity instead of dry air the {} rises by {}"
)
EFFICIENCY_REASON = (
    "the isentropic efficiencies are printed without decimals (85 % and 88 %), their rounding changes the {} by up to "
    "{}"
)
# rounding: last printed digit of Table 2. The curves of the figures have
# their own reading accuracy, see READING_ACCURACY. Quantities with an
# unknown cause of the difference have no model tolerance.
TOLERANCE_COLUMNS = ["quantity", "atol", "rtol", "model_atol", "model_rtol", "reason"]
COMMON_TOLERANCES = [
    ("P_E", 0.5, 0.0, 0.0, 0.01, HUMIDITY_REASON.format("power", "0.75 %")),
    ("T_exh", 0.05, 0.0, 1.5, 0.0, HUMIDITY_REASON.format("exhaust temperature", "1.4 K")),
    ("TIT", 0.5, 0.0, 0.5, 0.0, ""),
]
SIMPLE_TOLERANCES = pd.DataFrame(COMMON_TOLERANCES + [
    ("eta_th", 0.005, 0.0, 0.005, 0.0, ""),
    ("m_in", 0.04, 0.0, 0.04, 0.0, ""),
    ("pr", 0.01, 0.0, 0.01, 0.0, ""),
], columns=TOLERANCE_COLUMNS).set_index("quantity")
COMPLEX_TOLERANCES = pd.DataFrame(COMMON_TOLERANCES + [
    ("eta_th", 0.005, 0.0, 0.3, 0.0, EFFICIENCY_REASON.format("thermal efficiency", "0.6 percentage points")),
    ("m_in", 0.04, 0.0, 0.08, 0.0, EFFICIENCY_REASON.format("mass flow at part load", "0.08 kg/s")),
    ("pr", 0.01, 0.0, 0.03, 0.0, EFFICIENCY_REASON.format("pressure ratio at part load", "0.03")),
], columns=TOLERANCE_COLUMNS).set_index("quantity")
# demonstrated on the full-load end of the curves, where Tables 1 and 2 print
# the values
READING_ACCURACY = {"pr": 0.01, "m_in": 0.04, "eta_th": 0.015, "T_exh": 0.2}

COMMON_NOTE = (
    "The paper does not name its property model and gives neither the ambient humidity nor the composition of the "
    "marine gas oil. The model uses dry air and n-dodecane with the printed lower heating value."
)
SIMPLE_NOTES = [
    "The thermal efficiency is 0.26 percentage points below Table 2 at full load and 0.13 to 0.25 below Fig. 14 at "
    "part load. The cause is not known: the humidity and the rounding of the printed efficiencies change it by less "
    "than 0.1 percentage points.",
    "Some pressure ratios (up to 0.02) and inlet mass flows (up to 0.1 kg/s) differ from the curves by more than the "
    "reading accuracy. The cause is not known.",
    "At 10 % load the curves of the pressure ratio and the exhaust temperature do not reach the load, so these values "
    "are not compared.",
]
COMPLEX_NOTES = [
    "At 10 % load the curve of the pressure ratio does not reach the load, so this value is not compared.",
]
SIMPLE_MAP_NOTE = (
    "The thermal efficiency at full load is 0.26 percentage points below Table 2. The cause is not known: the "
    "humidity and the rounding of the printed efficiencies change it by less than 0.1 percentage points."
)
MAP_NOTES = [
    "The maps do not change the full load point, it has the same small differences as with turbine constants.",
    "Between 20 and 90 % load the exhaust temperature is 21 to 43 K higher, the inlet mass flow 1.9 to 4.0 kg/s and "
    "the pressure ratio 0.4 to 0.8 lower than in the paper. The thermal efficiency is 0.5 to 0.9 percentage points "
    "lower between 40 and 90 % load. The difference builds up between 100 and 93 % load, where the gas generator "
    "slows down to 90 % speed. Our reading of the maps does not fit together with the text: in Fig. 8 the compressor turbine loses 2.8 "
    "percentage points of efficiency between 100 and 90 % speed, the text calls this efficiency more or "
    "less unaffected by the load.",
    "With a compressor turbine efficiency that does not depend on the speed, the pressure ratio agrees within 0.35 "
    "and the mass flow within 0.7 kg/s, but the exhaust temperature is then 15 to 62 K too low and the thermal "
    "efficiency 0.3 to 2.6 percentage points too high. The paper does not say how its simulation tool reads the "
    "turbine maps.",
    "At 30 % load the thermal efficiency agrees with the paper by coincidence: the difference changes its sign there, "
    "at 20 % load the model is 0.3 to 0.4 percentage points higher.",
]

# part load with component maps: all values deviate, see MAP_NOTES
SPEED_NOTE = (
    "maps as printed: the efficiency of the compressor turbine drops with the speed (Fig. 8), against the text of the "
    "paper, so that {}"
)
MAP_DEVIATION_NOTES = {
    "T_exh": SPEED_NOTE.format("more heat is needed for the same power and the exhaust gas is hotter"),
    "m_in": SPEED_NOTE.format("the gas generator runs slower than in the paper"),
    "pr": SPEED_NOTE.format("the gas generator runs slower than in the paper"),
    "eta_th": SPEED_NOTE.format("more fuel is needed"),
}
LOW_LOAD_NOTE = (
    "maps as printed: the difference of the thermal efficiency changes its sign at about 30 % load, below the model is "
    "more efficient than the paper"
)


def design_reference(model):
    rows = [
        ("design", "full load", "plant", quantity, value, UNITS[quantity], "Table 2")
        for quantity, value in DESIGN[model].items()
    ]
    ref = pd.DataFrame(rows, columns=INDEX + ["value", "unit_of_measure", "source"])
    ref["note"] = ""
    return ref.set_index(INDEX)


def part_load_reference(model, data):
    """Curves of the figures, the values with component maps have a note on
    their deviation."""
    maps = data is MAP_PART_LOAD
    rows = []
    for load, *values in data[model]:
        for quantity, value in zip(PART_LOAD_COLUMNS[1:], values):
            if value is None:
                continue
            note = MAP_DEVIATION_NOTES[quantity] if maps else ""
            if maps and quantity == "eta_th" and load <= 30:
                note = LOW_LOAD_NOTE
            rows.append((
                "part_load", f"load {load}", "plant", quantity, value, UNITS[quantity], FIGURES[quantity], note,
                READING_ACCURACY[quantity],
            ))
    columns = INDEX + ["value", "unit_of_measure", "source", "note", "atol"]
    return pd.DataFrame(rows, columns=columns).set_index(INDEX)


def reference(model, part_load_data):
    return pd.concat([design_reference(model), part_load_reference(model, part_load_data)])

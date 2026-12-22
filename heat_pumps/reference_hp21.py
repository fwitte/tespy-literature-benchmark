"""Published values of Jørgensen, Ommen, Elmegaard (2021), Int. J.
Refrigeration 129, 301-316: state points of Figs. A1-A6 (T in degC, p in bar,
h in kJ/kg with the EES/IIR reference, x) and the COP and intermediate
pressures of Table 3.

Units are numbered from the sink inlet side (unit 1 is the coldest). x is
only given for saturated and two-phase states (NaN otherwise).

The tables below are complete transcriptions of the figures.
:py:func:`reference` returns the values of one case that the model
calculates (see :code:`COMPARED`) in the long format of the harness: one row
per value, index (table, unit, item, quantity).
"""
from math import nan

import pandas as pd

from tables import to_long

SOURCE = (
    "Jørgensen, Ommen, Elmegaard (2021), Quantification and comparison of "
    "COP improvement approaches for large-scale ammonia heat pump systems, "
    "Int. J. Refrigeration 129, 301-316, doi:10.1016/j.ijrefrig.2021.04.016"
)


def _states(rows):
    return pd.DataFrame(rows, columns=["unit", "state", "T", "p", "h", "x"]).set_index(["unit", "state"])


def _water(rows):
    return pd.DataFrame(rows, columns=["unit", "heat_exchanger", "T"]).set_index(["unit", "heat_exchanger"])


def _source(rows):
    table = pd.DataFrame(rows, columns=["unit", "T"])
    table["item"] = "outlet"
    return table.set_index(["unit", "item"])


REFRIGERANT_C1A = _states([  # Fig. A1
    (1, "suction", 1.5, 4.4, 1465, nan),
    (1, "dis", 201.9, 36.2, 1891, nan),
    (1, "cond_in", 74.0, 36.2, 1481, 1),
    (1, "cond_out", 74.0, 36.2, 567, 0),
    (1, "sc_out", 52.5, 36.2, 453, nan),
    (1, "valve_out", 0.5, 4.4, 453, nan),
    (1, "evap_in", 0.5, 4.4, 202, 0),
    (1, "evap_out", 0.5, 4.4, 1085, 0.7),
])
WATER_C1A = _water([  # Fig. A1, water after each heat exchanger
    (1, "sc", 52.4),
    (1, "cond", 71.8),
    (1, "dshh", 80.0),
])
SOURCE_C1A = _source([  # Fig. A1, source after the evaporator
    (1, 3.0),
])

REFRIGERANT_C1B = _states([  # Fig. A2
    (1, "lp_suction", 1.5, 4.4, 1465, nan),
    (1, "lp_dis", 88.5, 13.1, 1643, nan),
    (1, "dshl_out", 52.5, 13.1, 1545, nan),
    (1, "hp_suction", 35.2, 13.1, 1491, nan),
    (1, "hp_dis", 127.1, 39.4, 1666, nan),
    (1, "cond_in", 78.1, 39.4, 1477, 1),
    (1, "cond_out", 78.1, 39.4, 590, 0),
    (1, "sc_out", 54.5, 39.4, 463, nan),
    (1, "hpv_out", 34.2, 13.1, 463, 0.1),
    (1, "it_liq", 34.2, 13.1, 362, 0),
    (1, "lpv_out", 0.5, 4.4, 362, 0.1),
    (1, "evap_in", 0.5, 4.4, 202, 0),
    (1, "evap_out", 0.5, 4.4, 1085, 0.7),
])
WATER_C1B = _water([  # Fig. A2, water after each heat exchanger
    (1, "dshl", 52.0),
    (1, "sc", 54.9),
    (1, "cond", 75.6),
    (1, "dshh", 80.0),
])
SOURCE_C1B = _source([  # Fig. A2, source after the evaporator
    (1, 3.0),
])

REFRIGERANT_C2A = _states([  # Fig. A3
    (1, "suction", 1.5, 4.4, 1465, nan),
    (1, "dis", 175.8, 28.6, 1834, nan),
    (1, "cond_in", 63.8, 28.6, 1488, 1),
    (1, "cond_out", 63.8, 28.6, 512, 0),
    (1, "sc_out", 52.5, 28.6, 453, nan),
    (1, "valve_out", 0.5, 4.4, 453, 0.2),
    (1, "evap_in", 0.5, 4.4, 202, 0),
    (1, "evap_out", 0.5, 4.4, 1085, 0.7),
    (2, "suction", 5.1, 5.0, 1469, nan),
    (2, "dis", 202, 39.6, 1886, nan),
    (2, "cond_in", 78.0, 39.6, 1477, 1),
    (2, "cond_out", 78.0, 39.6, 590, 0),
    (2, "sc_out", 67.5, 39.6, 531, nan),
    (2, "valve_out", 4.1, 5.0, 531, 0.3),
    (2, "evap_in", 4.1, 5.0, 219, 0),
    (2, "evap_out", 4.1, 5.0, 1092, 0.7),
])
WATER_C2A = _water([  # Fig. A3, water after each heat exchanger
    (1, "sc", 50.7),
    (1, "cond", 61.3),
    (1, "dshh", 65.0),
    (2, "sc", 65.7),
    (2, "cond", 75.5),
    (2, "dshh", 80.0),
])
SOURCE_C2A = _source([  # Fig. A3, source after the evaporator
    (2, 6.6),
    (1, 3.0),
])

REFRIGERANT_C2B = _states([  # Fig. A4
    (1, "lp_suction", 1.5, 4.4, 1465, nan),
    (1, "lp_dis", 76.2, 11.4, 1618, nan),
    (1, "dshl_out", 52.5, 11.4, 1555, nan),
    (1, "hp_suction", 30.3, 11.4, 1489, nan),
    (1, "hp_dis", 108.1, 29.9, 1654, nan),
    (1, "cond_in", 65.7, 29.9, 1487, 1),
    (1, "cond_out", 65.7, 29.9, 521, 0),
    (1, "sc_out", 53.2, 29.9, 457, nan),
    (1, "hpv_out", 29.3, 11.4, 457, 0.1),
    (1, "it_liq", 29.3, 11.4, 338, 0),
    (1, "lpv_out", 0.5, 4.4, 338, 0.1),
    (1, "evap_in", 0.5, 4.4, 202, 0),
    (1, "evap_out", 0.5, 4.4, 1085, 0.7),
    (2, "lp_suction", 5.1, 5.0, 1469, nan),
    (2, "lp_dis", 89.0, 14.4, 1640, nan),
    (2, "dshl_out", 67.5, 14.4, 1582, nan),
    (2, "hp_suction", 38.2, 14.4, 1492, nan),
    (2, "hp_dis", 126.9, 41.5, 1659, nan),
    (2, "cond_in", 80.1, 41.5, 1474, 1),
    (2, "cond_out", 80.1, 41.5, 601, 0),
    (2, "sc_out", 68.1, 41.5, 534, nan),
    (2, "hpv_out", 37.2, 14.4, 534, 0.1),
    (2, "it_liq", 37.2, 14.4, 377, 0),
    (2, "lpv_out", 4.1, 5.0, 377, 0.1),
    (2, "evap_in", 4.1, 5.0, 219, 0),
    (2, "evap_out", 4.1, 5.0, 1092, 0.7),
])
WATER_C2B = _water([  # Fig. A4, water after each heat exchanger
    (1, "dshl", 50.7),
    (1, "sc", 51.4),
    (1, "cond", 63.2),
    (1, "dshh", 65.0),
    (2, "dshl", 65.6),
    (2, "sc", 66.5),
    (2, "cond", 77.6),
    (2, "dshh", 80.0),
])
SOURCE_C2B = _source([  # Fig. A4, source after the evaporator
    (2, 6.6),
    (1, 3.0),
])

REFRIGERANT_C3A = _states([  # Fig. A5
    (1, "suction", 1.5, 4.4, 1465, nan),
    (1, "dis", 166.3, 26.2, 1813, nan),
    (1, "cond_in", 60.1, 26.2, 1489, 1),
    (1, "cond_out", 60.1, 26.2, 493, 0),
    (1, "sc_out", 52.5, 26.2, 453, nan),
    (1, "valve_out", 0.5, 4.4, 453, 0.2),
    (1, "evap_in", 0.5, 4.4, 202, 0),
    (1, "evap_out", 0.5, 4.4, 1085, 0.7),
    (2, "suction", 3.9, 4.8, 1468, nan),
    (2, "dis", 184.8, 33.0, 1850, nan),
    (2, "cond_in", 69.8, 33.0, 1484, 1),
    (2, "cond_out", 69.8, 33.0, 544, 0),
    (2, "sc_out", 62.5, 33.0, 505, nan),
    (2, "valve_out", 2.9, 4.8, 505, 0.2),
    (2, "evap_in", 2.9, 4.8, 213, 0),
    (2, "evap_out", 2.9, 4.8, 1090, 0.7),
    (3, "suction", 6.3, 5.2, 1470, nan),
    (3, "dis", 202.8, 40.9, 1886, nan),
    (3, "cond_in", 79.4, 40.9, 1475, 1),
    (3, "cond_out", 79.4, 40.9, 597, 0),
    (3, "sc_out", 72.5, 40.9, 558, nan),
    (3, "valve_out", 5.3, 5.2, 558, 0.3),
    (3, "evap_in", 5.3, 5.2, 224, 0),
    (3, "evap_out", 5.3, 5.2, 1095, 0.7),
])
WATER_C3A = _water([  # Fig. A5, water after each heat exchanger
    (1, "sc", 50.3),
    (1, "cond", 57.6),
    (1, "dshh", 60.0),
    (2, "sc", 60.3),
    (2, "cond", 67.3),
    (2, "dshh", 70.0),
    (3, "sc", 70.3),
    (3, "cond", 76.9),
    (3, "dshh", 80.0),
])
SOURCE_C3A = _source([  # Fig. A5, source after the evaporator
    (3, 7.8),
    (2, 5.4),
    (1, 3.0),
])

REFRIGERANT_C3B = _states([  # Fig. A6
    (1, "lp_suction", 1.5, 4.4, 1465, nan),
    (1, "lp_dis", 71.8, 10.9, 1609, nan),
    (1, "dshl_out", 52.5, 10.9, 1558, nan),
    (1, "hp_suction", 28.6, 10.9, 1488, nan),
    (1, "hp_dis", 101.5, 27.0, 1629, nan),
    (1, "cond_in", 61.4, 27.0, 1489, 1),
    (1, "cond_out", 61.4, 27.0, 499, 0),
    (1, "sc_out", 52.9, 27.0, 455, nan),
    (1, "hpv_out", 27.6, 10.9, 455, 0.1),
    (1, "it_liq", 27.6, 10.9, 330, 0),
    (1, "lpv_out", 0.5, 4.4, 330, 0.1),
    (1, "evap_in", 0.5, 4.4, 202, 0),
    (1, "evap_out", 0.5, 4.4, 1085, 0.7),
    (2, "lp_suction", 3.9, 4.8, 1468, nan),
    (2, "lp_dis", 80.7, 12.7, 1625, nan),
    (2, "dshl_out", 62.5, 12.8, 1576, nan),
    (2, "hp_suction", 34.0, 12.8, 1491, nan),
    (2, "hp_dis", 114.4, 34.0, 1644, nan),
    (2, "cond_in", 71.1, 34.0, 1483, 1),
    (2, "cond_out", 71.1, 34.0, 551, 0),
    (2, "sc_out", 62.8, 34.0, 507, nan),
    (2, "hpv_out", 33.0, 12.8, 507, 0.1),
    (2, "it_liq", 33.0, 12.8, 356, 0),
    (2, "lpv_out", 2.9, 4.8, 356, 0.1),
    (2, "evap_in", 2.9, 4.8, 213, 0),
    (2, "evap_out", 2.9, 4.8, 1090, 0.7),
    (3, "lp_suction", 6.2, 5.2, 1470, nan),
    (3, "lp_dis", 89.3, 14.8, 1639, nan),
    (3, "dshl_out", 72.5, 14.8, 1594, nan),
    (3, "hp_suction", 39.2, 14.8, 1493, nan),
    (3, "hp_dis", 127.0, 42.2, 1657, nan),
    (3, "cond_in", 80.9, 42.2, 1473, 1),
    (3, "cond_out", 80.9, 42.2, 605, 0),
    (3, "sc_out", 72.8, 42.2, 560, nan),
    (3, "hpv_out", 38.2, 14.8, 560, 0.2),
    (3, "it_liq", 38.3, 14.8, 382, 0),
    (3, "lpv_out", 5.2, 5.2, 382, 0.1),
    (3, "evap_in", 5.2, 5.2, 224, 0),
    (3, "evap_out", 5.2, 5.2, 1095, 0.7),
])
WATER_C3B = _water([  # Fig. A6, water after each heat exchanger
    (1, "dshl", 50.4),
    (1, "sc", 50.7),
    (1, "cond", 58.9),
    (1, "dshh", 60.0),
    (2, "dshl", 60.4),
    (2, "sc", 60.7),
    (2, "cond", 68.6),
    (2, "dshh", 70.0),
    (3, "dshl", 70.3),
    (3, "sc", 70.7),
    (3, "cond", 78.4),
    (3, "dshh", 80.0),
])
SOURCE_C3B = _source([  # Fig. A6, source after the evaporator
    (3, 7.7),
    (2, 5.4),
    (1, 3.0),
])

# Table 3: COP and intermediate pressure per unit in bar
KPI = pd.DataFrame([
    ("c1a", 2.98), ("c1b", 3.45), ("c2a", 3.07), ("c2b", 3.64),
    ("c3a", 3.10), ("c3b", 3.71),
], columns=["case", "COP"]).set_index("case")
INTERMEDIATE_PRESSURE = pd.DataFrame([
    ("c1b", 1, 13.2),
    ("c2b", 1, 11.5), ("c2b", 2, 14.4),
    ("c3b", 1, 10.9), ("c3b", 2, 12.8), ("c3b", 3, 14.8),
], columns=["case", "unit", "p_int"]).set_index(["case", "unit"])

CASES = {
    "c1a": {
        "units": ["A"], "figure": "A1",
        "refrigerant": REFRIGERANT_C1A, "water": WATER_C1A, "source": SOURCE_C1A,
    },
    "c1b": {
        "units": ["B"], "figure": "A2",
        "refrigerant": REFRIGERANT_C1B, "water": WATER_C1B, "source": SOURCE_C1B,
    },
    "c2a": {
        "units": ["A", "A"], "figure": "A3",
        "refrigerant": REFRIGERANT_C2A, "water": WATER_C2A, "source": SOURCE_C2A,
    },
    "c2b": {
        "units": ["B", "B"], "figure": "A4",
        "refrigerant": REFRIGERANT_C2B, "water": WATER_C2B, "source": SOURCE_C2B,
    },
    "c3a": {
        "units": ["A", "A", "A"], "figure": "A5",
        "refrigerant": REFRIGERANT_C3A, "water": WATER_C3A, "source": SOURCE_C3A,
    },
    "c3b": {
        "units": ["B", "B", "B"], "figure": "A6",
        "refrigerant": REFRIGERANT_C3B, "water": WATER_C3B, "source": SOURCE_C3B,
    },
}

# state quantities the model calculates. The others are inputs (superheat,
# vapour quality of the evaporator outlet, water temperature between the
# units) or repeat the pressure or temperature of one of these states
COMPARED = {
    ("refrigerant", "dis"): ["T"],
    ("refrigerant", "lp_dis"): ["T"],
    ("refrigerant", "hp_dis"): ["T"],
    ("refrigerant", "cond_in"): ["T", "p"],
    ("refrigerant", "sc_out"): ["T"],
    ("refrigerant", "it_liq"): ["T", "p"],
    ("refrigerant", "valve_out"): ["x"],
    ("refrigerant", "hpv_out"): ["x"],
    ("refrigerant", "lpv_out"): ["x"],
    ("refrigerant", "evap_in"): ["T", "p"],
    ("water", "dshl"): ["T"],
    ("water", "sc"): ["T"],
    ("water", "cond"): ["T"],
    ("source", "outlet"): ["T"],
    ("kpi", "plant"): ["COP"],
    ("kpi", "intermediate"): ["p_int"],
}
DISCHARGE_STATES = ("dis", "lp_dis", "hp_dis")

# half of the last printed digit
TOLERANCES = pd.DataFrame([
    ("T", 0.05, 0.0,
     "The paper uses EES with the ammonia equation of state of Tillner-Roth et al. (1993), CoolProp the one of "
     "Gao et al. (2023). With the older equation the discharge temperatures of the model rise by up to 0.34 K."),
    ("p", 0.05, 0.0, ""), ("x", 0.05, 0.0, ""), ("COP", 0.005, 0.0, ""), ("p_int", 0.05, 0.0, ""),
], columns=["quantity", "atol", "rtol", "reason"]).set_index("quantity")
# effect of the equation of state on the discharge temperatures in K
DISCHARGE_MODEL_ATOL = 0.35

_CUT_OFF = (
    "Some labels of the figures are cut off instead of rounded: Fig. A6 prints 38.2 and 38.3 degC for the same "
    "saturated state, and Fig. A2 prints 13.1 bar where Table 3 prints 13.2 bar."
)
# values that do not fit together with other values of the paper, with a model
# tolerance where the cause is the rounding of the printed values
DEVIATIONS = pd.DataFrame([
    ("c1a", "water", 1, "cond", "T", nan,
     "These values of Fig. A1 do not fit together in our calculation: with the printed condensation temperature of "
     "74.0 degC and the pinch of 2.5 K the water leaves the condenser at 71.5 degC."),
    ("c1b", "refrigerant", 1, "cond_in", "p", nan,
     "These values of Fig. A2 do not fit together in our calculation: the saturation pressure at the printed "
     "condensation temperature of 78.1 degC is 39.7 bar (Fig. A3 prints 39.6 bar at 78.0 degC)."),
    ("c1b", "refrigerant", 1, "it_liq", "p", 0.1, _CUT_OFF),
    ("c2b", "refrigerant", 1, "it_liq", "T", 0.1, _CUT_OFF),
    ("c2b", "refrigerant", 1, "cond_in", "p", 0.1, _CUT_OFF),
    ("c2b", "kpi", 1, "intermediate", "p_int", 0.06,
     "Fig. A4 prints 11.4 bar for this pressure. The 11.5 bar of Table 3 are the geometric mean of the rounded "
     "pressures 4.4 and 29.9 bar."),
    ("c3b", "refrigerant", 2, "it_liq", "p", 0.1,
     "Fig. A6 prints 12.7 bar at the low-stage discharge and 12.8 bar here for the same pressure."),
    ("c3b", "kpi", 2, "intermediate", "p_int", 0.06,
     "Fig. A6 prints both 12.7 and 12.8 bar for this pressure. The 12.8 bar of Table 3 are the geometric mean of the "
     "rounded pressures 4.8 and 34.0 bar."),
    ("c3b", "water", 2, "dshl", "T", nan,
     "These values of Fig. A6 do not fit together in our calculation: the refrigerant leaves the subcooler 2.5 K above "
     "this temperature at 62.8 degC, which gives 60.3 degC for the water."),
], columns=["case", "table", "unit", "item", "quantity", "model_atol", "note"])

NOTES = [
    "The paper does not state a motor efficiency. The value of 0.98 is taken from the EES code of the authors, "
    "without it the COP would be 2 % higher.",
]

_WATER_NOTE = (
    "In unit 1 the water temperature behind the {} is {} K below the printed value, slightly more than the rounding of "
    "the print. The cause is unknown."
)
CASE_NOTES = {
    "c2a": [_WATER_NOTE.format("subcooler", 0.06)],
    "c2b": [
        _WATER_NOTE.format("low-stage desuperheater", 0.05)
        + " The refrigerant temperature behind the subcooler, 2.5 K above it, deviates in the same way."
    ],
    "c3b": [
        _WATER_NOTE.format("low-stage desuperheater", 0.05)
        + " The refrigerant temperature behind the subcooler, 2.5 K above it, deviates in the same way."
    ],
}

UNITS = {"T": "degC", "p": "bar", "x": "-", "COP": "-", "p_int": "bar"}


def is_compared(case, table, unit, item, quantity):
    """Whether the model calculates the published value."""
    if quantity not in COMPARED.get((table, item), []):
        return False
    if unit == 1 and (table, item, quantity) in [("refrigerant", "evap_in", "T"), ("source", "outlet", "T")]:
        # the outlet temperature of the source is an input
        return False
    # the subcooler inlet of a one-stage unit has the given water inlet temperature
    return not (item == "sc_out" and CASES[case]["units"][unit - 1] == "A")


def reference(case):
    """Compared values of one case, one row per value.

    Index (table, unit, item, quantity), columns value, unit_of_measure,
    source, note, atol, model_atol.
    """
    data = CASES[case]
    rows = [(0, "plant", KPI.loc[case, "COP"], nan)]
    if case in INTERMEDIATE_PRESSURE.index.get_level_values("case"):
        rows += [(unit, "intermediate", nan, p) for unit, p in INTERMEDIATE_PRESSURE.loc[case, "p_int"].items()]
    kpi = pd.DataFrame(rows, columns=["unit", "item", "COP", "p_int"]).set_index(["unit", "item"])
    ref = to_long({
        "refrigerant": data["refrigerant"], "water": data["water"],
        "source": data["source"], "kpi": kpi,
    }).to_frame()
    ref = ref[[is_compared(case, *key) for key in ref.index]].copy()
    figure = f"Fig. {data['figure']}"
    tables = ref.index.get_level_values("table")
    ref["source"] = [("Table 3" if table == "kpi" else figure) for table in tables]
    ref["unit_of_measure"] = ref.index.get_level_values("quantity").map(UNITS)
    ref["note"] = ""
    ref["atol"] = nan
    ref["model_atol"] = nan
    ref.loc[ref.index.get_level_values("item").isin(DISCHARGE_STATES), "model_atol"] = DISCHARGE_MODEL_ATOL
    if case == "c2a":
        # Fig. A3 prints this temperature without a decimal
        ref.loc[("refrigerant", 2, "dis", "T"), "atol"] = 0.5
    for row in DEVIATIONS[DEVIATIONS["case"] == case].itertuples():
        key = (row.table, row.unit, row.item, row.quantity)
        ref.loc[key, "note"] = row.note
        ref.loc[key, "model_atol"] = row.model_atol
    return ref[["value", "unit_of_measure", "source", "note", "atol", "model_atol"]]

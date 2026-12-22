"""Published optima of the ammonia heat pump papers.

- HP-21 Table 4: serial heat exchanger network, optimal load share and intermediate pressure.
- HP-21 Table 5: pinch target, optimal key temperatures, load share and
  intermediate pressure.
- HP-18 Table 5: COP and intermediate temperatures T_m of the heat
  exchanger networks HEN (1) to (3), where the paper optimized the
  intermediate pressures, and the HENopt column (pinch target).

The optimal decision variables are inputs of the optimum cases, the
reference functions only return the results at the optimum.

The reference functions return one row per value with the index (table,
unit, item, quantity), table "optimum", unit 0 for the plant.
"""
from math import nan

import pandas as pd

import reference_hp18
import reference_hp21

# HP-21 Table 4: COP per case, load share and intermediate pressure in bar
# per unit
LOAD_COP = pd.DataFrame([
    ("c2a", 3.07), ("c3a", 3.11), ("c1b", 3.46), ("c2b", 3.64), ("c3b", 3.72),
], columns=["case", "COP"]).set_index("case")
LOAD_UNITS = pd.DataFrame([
    ("c2a", 1, 0.43, nan), ("c2a", 2, 0.57, nan),
    ("c3a", 1, 0.31, nan), ("c3a", 2, 0.30, nan), ("c3a", 3, 0.39, nan),
    ("c1b", 1, nan, 11.9),
    ("c2b", 1, 0.47, 11.5), ("c2b", 2, 0.53, 15.2),
    ("c3b", 1, 0.31, 11.4), ("c3b", 2, 0.32, 13.8), ("c3b", 3, 0.37, 16.4),
], columns=["case", "unit", "f_q", "p_int"]).set_index(["case", "unit"])

# HP-21 Table 5: COP per case, key temperatures in degC, load share and
# intermediate pressure in bar per unit
TARGET_COP = pd.DataFrame([
    ("c2a", 3.20), ("c3a", 3.28), ("c1b", 3.48), ("c2b", 3.74), ("c3b", 3.84),
], columns=["case", "COP"]).set_index("case")
TARGET_UNITS = pd.DataFrame([
    ("c2a", 1, 63.9, 52.5, nan, 0.48, nan), ("c2a", 2, 75.1, 52.5, nan, 0.52, nan),
    ("c3a", 1, 60.5, 52.5, nan, 0.33, nan), ("c3a", 2, 68.6, 52.5, nan, 0.35, nan),
    ("c3a", 3, 75.5, 52.5, nan, 0.32, nan),
    ("c1b", 1, 77.6, 52.5, 52.5, nan, 13.6),
    ("c2b", 1, 66.3, 52.5, 52.5, 0.49, 12.8), ("c2b", 2, 78.9, 52.5, 52.5, 0.51, 14.3),
    ("c3b", 1, 61.9, 52.5, 52.5, 0.32, 12.5), ("c3b", 2, 70.9, 52.5, 52.5, 0.33, 13.6),
    ("c3b", 3, 79.4, 52.5, 52.5, 0.35, 14.8),
], columns=["case", "unit", "T_cond", "T_sc_out", "T_dshl_out", "f_q", "p_int"]).set_index(["case", "unit"])

# HP-18 Table 5, HENopt column, per unit: discharge temperatures of the high
# and low stage, condensation and subcooler outlet temperature, intermediate
# saturation temperature in degC, compressor powers in kW
HP18_TARGET_UNITS = pd.DataFrame([
    (1, 94.7, 90.5, 64.8, 54.3, 33.7, 336, 270),
    (2, 107.0, 95.6, 78.4, 54.7, 35.8, 416, 425),
], columns=["unit", "T_hp_dis", "T_lp_dis", "T_cond", "T_sc_out", "T_m", "W_low", "W_high"]).set_index("unit")
HP18_TARGET_PLANT = {"COP": 3.46, "dT_min": 3.0}

# half of the last printed digit
TOLERANCES = pd.DataFrame([
    ("COP", 0.005, 0.0,
     "The published key temperatures (0.1 K) and load shares (0.01) are rounded inputs of the model. Their rounding "
     "changes the COP by up to 0.008."),
    ("dT_min", 0.05, 0.0,
     "The published key temperatures (0.1 K) and load shares (0.01) are rounded inputs of the model. Half a digit of "
     "one load share alone changes the minimum temperature difference by up to 0.15 K."),
    ("T_hp_dis", 0.05, 0.0, ""), ("T_lp_dis", 0.05, 0.0, ""), ("W_low", 0.5, 0.0, ""), ("W_high", 0.5, 0.0, ""),
], columns=["quantity", "atol", "rtol", "reason"]).set_index("quantity")

UNITS = {
    "COP": "-", "T_hp_dis": "degC", "T_lp_dis": "degC", "W_low": "kW", "W_high": "kW", "dT_min": "K",
}

LOAD_NOTES = []
LOAD_CASE_NOTES = {
    "c2b": [
        "The COP is 0.006 above the published value, slightly more than the rounding of the print. The cause is "
        "unknown."
    ],
}
TARGET_NOTES = [
    "The pinch target has no heat exchanger network. The minimum temperature difference is the smallest vertical "
    "distance between the hot composite curve of all refrigerant streams and the cold composite curve of the district "
    "heating water. The paper limits it to 2.5 K.",
]
HP18_NOTES = reference_hp18.NOTES
HP18_TARGET_NOTES = [
    "The pinch target has no heat exchanger network. The minimum temperature difference is the smallest vertical "
    "distance between the hot composite curve of all refrigerant and oil streams and the cold composite curve of the "
    "district heating water. The paper limits it to 3.0 K.",
    "The paper does not publish the refrigerant temperature at the outlet of the low-stage desuperheater. It is taken "
    "from the solution of the heat exchanger network HEN (1).",
    reference_hp18.OIL_NOTE,
    reference_hp18.STAGE_NOTE,
]


def _table(plant, units, source):
    """Plant values (dict) and unit values (DataFrame indexed by unit) to
    the long format."""
    rows = [("optimum", 0, "plant", q, v) for q, v in plant.items()]
    for unit, row in units.iterrows():
        rows += [("optimum", unit, "unit", q, v) for q, v in row.dropna().items()]
    ref = pd.DataFrame(rows, columns=["table", "unit", "item", "quantity", "value"])
    ref = ref.set_index(["table", "unit", "item", "quantity"]).sort_index()
    ref["unit_of_measure"] = ref.index.get_level_values("quantity").map(UNITS)
    ref["source"] = source
    ref["note"] = ""
    ref["atol"] = nan
    ref["model_atol"] = nan
    return ref


def load_reference(case):
    """HP-21 Table 4, COP at the optimal load share and intermediate
    pressure."""
    return _table({"COP": LOAD_COP.loc[case, "COP"]}, pd.DataFrame(), "Table 4")


def target_reference(case):
    """HP-21 Table 5, COP of the pinch target and its constraint."""
    if case == "c1b":
        # the pinch is at the cold end, where the temperatures are inputs
        return _table({"COP": TARGET_COP.loc[case, "COP"]}, pd.DataFrame(), "Table 5")
    ref = _table({"COP": TARGET_COP.loc[case, "COP"], "dT_min": 2.5}, pd.DataFrame(), "Table 5")
    key = ("optimum", 0, "plant", "dT_min")
    ref.loc[key, "source"] = "Sec. 2.3.2 (constraint)"
    ref.loc[key, "model_atol"] = 0.15
    ref.loc[("optimum", 0, "plant", "COP"), "model_atol"] = 0.008
    return ref


def hp18_reference(hen):
    """HP-18 Table 5, COP of one heat exchanger network."""
    plant = reference_hp18.TABLE5_PLANT.loc[hen, ["COP"]].to_dict()
    return _table(plant, pd.DataFrame(), "Table 5")


def hp18_target_reference():
    """HP-18 Table 5, column HENopt."""
    units = HP18_TARGET_UNITS.drop(columns=["T_cond", "T_sc_out", "T_m"])
    ref = _table(HP18_TARGET_PLANT, units, "Table 5 (HENopt)")
    key = ("optimum", 0, "plant", "dT_min")
    ref.loc[key, "source"] = "Sec. 2.2 (constraint)"
    ref.loc[key, "model_atol"] = 0.1
    ref.loc[key, "note"] = (
        "The paper itself states an actual minimum of 2.9 K instead of the 3.0 K of the constraint, caused by the "
        "temperature intervals of its pinch analysis (Sec. 3.1)."
    )
    key = ("optimum", 2, "unit", "T_hp_dis")
    # printed without a decimal
    ref.loc[key, "atol"] = 0.5
    return ref


SOURCE_HP21 = reference_hp21.SOURCE
SOURCE_HP18 = reference_hp18.SOURCE

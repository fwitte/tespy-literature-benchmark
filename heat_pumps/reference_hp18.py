"""Published values of Jørgensen, Ommen, Markussen, Rothuizen, Hoffmann,
Elmegaard (2018), Design and optimization of the heat exchanger network for
district heating ammonia heat pumps connected in series, 13th IIR Gustav
Lorentzen Conference, doi:10.18462/iir.gl.2018.1400.

- Table 4: per heat exchanger the temperature difference at the water
  inlet side (dT_in), at the water outlet side (dT_out) and the duty, for
  the heat exchanger networks HEN (1), HEN (2) and HEN (3).
- Table 5: key temperatures, pressure ratios, condensing pressures,
  compressor powers and COP.

:py:func:`reference` returns the values of one network that the model
calculates, one row per value.
"""
from math import nan

import numpy as np
import pandas as pd

SOURCE = (
    "Jørgensen, Ommen, Markussen, Rothuizen, Hoffmann, Elmegaard (2018), "
    "Design and optimization of the heat exchanger network for district "
    "heating ammonia heat pumps connected in series, 13th IIR Gustav "
    "Lorentzen Conference, pp. 1225-1235, doi:10.18462/iir.gl.2018.1400"
)

# oil volume flow in l/min per unit and compressor stage (Table 2)
OIL_FLOW = {1: {"low": 85, "high": 100}, 2: {"low": 85, "high": 180}}
OIL_T = 70.0
OIL_RHO = 870.0

# Table 4: dT_in, dT_out in K and duty in kW per heat exchanger
TABLE4 = pd.DataFrame([
    (1, 1, "sc", 3.0, 17.3, 128.4), (1, 1, "dshl", 3.0, 35.1, 130.1),
    (1, 1, "cond", 12.9, 3.0, 1643.0), (1, 1, "dshh", 3.0, 34.0, 208.8),
    (1, 1, "ocl", 4.5, 22.6, 47.9), (1, 1, "och", 3.9, 32.8, 91.7),
    (1, 2, "sc", 3.0, 29.1, 297.9), (1, 2, "dshl", 3.0, 39.0, 172.9),
    (1, 2, "cond", 13.3, 3.0, 1725.0), (1, 2, "dshh", 3.0, 31.5, 258.6),
    (1, 2, "ocl", 4.2, 27.2, 61.1), (1, 2, "och", 3.3, 43.4, 234.7),
    (2, 1, "sc", 3.0, 12.8, 128.4), (2, 1, "dshl", 3.0, 33.8, 140.7),
    (2, 1, "cond", 12.8, 3.0, 1633.0), (2, 1, "dshh", 3.0, 33.2, 207.8),
    (2, 1, "ocl", 5.7, 21.9, 47.8), (2, 1, "och", 5.7, 19.6, 92.0),
    (2, 2, "sc", 3.0, 26.7, 300.7), (2, 2, "dshl", 3.0, 37.6, 183.1),
    (2, 2, "cond", 14.8, 3.0, 1714.0), (2, 2, "dshh", 3.0, 31.6, 258.8),
    (2, 2, "ocl", 5.7, 25.6, 57.7), (2, 2, "och", 5.7, 31.6, 235.8),
    (3, 1, "sc", 3.0, 15.6, 121.6), (3, 1, "dshl", 3.0, 6.6, 132.9),
    (3, 1, "cond", 15.6, 3.0, 1649.0), (3, 1, "dshh", 3.0, 16.2, nan),
    (3, 1, "dshh_ab", nan, nan, 211.4), (3, 1, "dshhb", 3.0, 19.6, 113.8),
    (3, 1, "ocl", 20.0, 6.6, 43.2), (3, 1, "och", 20.0, 19.6, 91.7),
    (3, 2, "sc", 3.0, 3.0, 292.2), (3, 2, "dshl", 3.0, 14.0, 194.0),
    (3, 2, "cond", 15.2, 3.0, 1727.0), (3, 2, "dshh", 3.0, 29.8, 249.4),
    (3, 2, "ocl", 20.0, 14.0, 62.6), (3, 2, "och", 20.0, 29.8, 224.8),
], columns=["hen", "unit", "item", "dT_in", "dT_out", "Q"]).set_index(["hen", "unit", "item"])

# Table 5 per HEN and unit: discharge temperatures of the high and low
# stage, condensation and subcooler outlet temperature, intermediate
# saturation temperature in degC, condensation pressure in bar
TABLE5_UNITS = pd.DataFrame([
    (1, 1, 99.5, 88.4, 67.2, 53.0, 32.6, 31.1),
    (1, 2, 111.0, 93.4, 81.5, 53.8, 34.7, 42.7),
    (2, 1, 99.6, 88.3, 67.3, 53.0, 32.6, 31.1),
    (2, 2, 112.0, 92.1, 81.2, 53.0, 34.0, 42.5),
    (3, 1, 99.5, 86.6, 66.5, 53.0, 31.6, 30.6),
    (3, 2, 110.0, 93.9, 80.4, 53.0, 35.0, 41.8),
], columns=["hen", "unit", "T_hp_dis", "T_lp_dis", "T_cond", "T_sc_out", "T_m", "p_cond"]).set_index(["hen", "unit"])

# Table 5 per HEN and compressor: pressure ratio and power in kW
TABLE5_COMPRESSORS = pd.DataFrame([
    (1, 1, "low", 3.2, 321), (1, 1, "high", 2.5, 298), (1, 2, "low", 3.4, 398), (1, 2, "high", 3.2, 462),
    (2, 1, "low", 3.2, 321), (2, 1, "high", 2.5, 297), (2, 2, "low", 3.3, 391), (2, 2, "high", 3.2, 465),
    (3, 1, "low", 3.1, 311), (3, 1, "high", 2.5, 302), (3, 2, "low", 3.4, 404), (3, 2, "high", 3.1, 446),
], columns=["hen", "unit", "item", "PR", "W"]).set_index(["hen", "unit", "item"])

TABLE5_PLANT = pd.DataFrame([(1, 3.38), (2, 3.39), (3, 3.42)], columns=["hen", "COP"]).set_index("hen")

NOTE_DSHH_AB = (
    "Table 4 prints 211.4 kW for part A. This is the total of the parts A and B (A alone: 211.4 - 113.8 = 97.6 kW), "
    "because only then do the heat exchangers of unit 1 add up to 2250 kW."
)
NOTE_SC = (
    "These values do not fit together in our calculation: the printed condensation temperature and the water "
    "temperature that follows from the printed duties give {} K."
)


def oil_heat_capacity():
    """Volumetric heat capacity of the oil in kJ/(m3 K), linear in the
    temperature, fitted to the oil cooler duties (Table 4) and discharge
    temperatures (Table 5) of all twelve oil coolers. For a linear heat
    capacity the duty is V (rho cp)(T_mean) (T_dis - T_oil,in) exactly.
    Returns intercept and slope (per degC)."""
    T_mean, rho_cp = [], []
    for (hen, unit, item), row in TABLE4.loc[(slice(None), slice(None), ["ocl", "och"]), :].iterrows():
        stage = "low" if item == "ocl" else "high"
        T_dis = TABLE5_UNITS.loc[(hen, unit), "T_lp_dis" if stage == "low" else "T_hp_dis"]
        V = OIL_FLOW[unit][stage] / 60e3
        rho_cp.append(row["Q"] / (V * (T_dis - OIL_T)))
        T_mean.append((T_dis + OIL_T) / 2)
    A = np.vstack([np.ones(len(T_mean)), T_mean]).T
    (a, b), *_ = np.linalg.lstsq(A, np.array(rho_cp), rcond=None)
    return float(a), float(b)


RHO_CP_A, RHO_CP_B = oil_heat_capacity()
OIL_T_DATA = (250.0, 450.0)
# heat capacity in J/(kg K) at OIL_T_DATA (K) for the incompressible wrapper
OIL_CP = tuple((RHO_CP_A + RHO_CP_B * (T - 273.15)) / OIL_RHO * 1e3 for T in OIL_T_DATA)

# half of the last printed digit
TOLERANCES = pd.DataFrame([
    ("T", 0.05, 0.0), ("p", 0.05, 0.0), ("PR", 0.05, 0.0), ("W", 0.5, 0.0), ("COP", 0.005, 0.0),
    ("dT_in", 0.05, 0.0), ("dT_out", 0.05, 0.0), ("Q", 0.05, 0.0),
], columns=["quantity", "atol", "rtol"]).set_index("quantity")

UNITS = {
    "T": "degC", "p": "bar", "PR": "-", "W": "kW", "COP": "-", "dT_in": "K", "dT_out": "K", "Q": "kW",
}

# values of Table 4 that are inputs or repeat another value of the network,
# (unit, item, quantity) per HEN: the duties of the oil coolers (the heat
# capacity of the oil is fitted to them), the pinch of 3.0 K, the
# temperature difference of parallel heat exchangers with the same streams
OIL_DUTIES = [(unit, item, "Q") for unit in (1, 2) for item in ("ocl", "och")]
PINCH_VALUES = [(unit, item, "dT_in") for unit in (1, 2) for item in ("sc", "dshl", "dshh")]
PINCH_VALUES += [(unit, "cond", "dT_out") for unit in (1, 2)]
NOT_CALCULATED = {
    1: OIL_DUTIES + PINCH_VALUES,
    2: OIL_DUTIES + PINCH_VALUES + [
        (1, "och", "dT_in"), (2, "ocl", "dT_in"), (2, "och", "dT_in"), (2, "och", "dT_out"),
    ],
    3: OIL_DUTIES + PINCH_VALUES + [
        (1, "dshhb", "dT_in"), (2, "sc", "dT_out"),
        *[(unit, item, quantity) for unit in (1, 2) for item in ("ocl", "och") for quantity in ("dT_in", "dT_out")],
    ],
}

OIL_NOTE = (
    "The paper gives no properties of the oil. The heat capacity of the oil in the model is fitted to the published "
    "duties and temperatures of the oil coolers."
)
STAGE_NOTE = (
    "The model splits the compressor power differently between the two stages. The low stages need more and the high "
    "stages less power than published, while the sum agrees within 0.3 %. The discharge temperatures and the duties of "
    "the desuperheaters deviate accordingly. The cause is unknown: lower intermediate temperatures (by 0.3 to 0.4 K) "
    "reproduce the published power of the low stage only."
)
NOTES = [OIL_NOTE, STAGE_NOTE]
CASE_NOTES = {
    1: ["In this network the water passes all heat exchangers in series (Fig. 2 of the paper)."],
    2: ["In this network groups of heat exchangers are connected in parallel on the water side (Fig. 6a)."],
    3: [
        "In this network the low-stage desuperheaters and the oil coolers are connected in parallel to the main water "
        "path, and the high-stage desuperheater of unit 1 is divided into the parts A and B (Fig. 6b)."
    ],
}


def _rows(table, name, source):
    """Wide table with the index (unit, item) to rows of the long format."""
    long = table.melt(ignore_index=False, var_name="quantity").dropna(subset=["value"]).reset_index()
    long["table"] = name
    long["source"] = source
    return long


def reference(hen):
    """Values of one HEN that the model calculates, index (table, unit,
    item, quantity), columns value, unit_of_measure, source, note,
    atol."""
    units = TABLE5_UNITS.loc[hen]
    states = pd.concat([
        pd.DataFrame({"unit": units.index, "item": "hp_dis", "T": units["T_hp_dis"]}),
        pd.DataFrame({"unit": units.index, "item": "lp_dis", "T": units["T_lp_dis"]}),
        pd.DataFrame({"unit": units.index, "item": "cond_in", "T": units["T_cond"], "p": units["p_cond"]}),
    ]).set_index(["unit", "item"])
    if hen == 1:
        # elsewhere this is the water inlet temperature of 50 degC plus the pinch of 3 K
        states.loc[(2, "sc_out"), "T"] = units.loc[2, "T_sc_out"]
    plant = TABLE5_PLANT.loc[[hen]].rename_axis("unit").rename(index={hen: 0})
    plant["item"] = "plant"
    ref = pd.concat([
        _rows(states, "state", "Table 5"),
        _rows(TABLE5_COMPRESSORS.loc[hen], "compressor", "Table 5"),
        _rows(plant.set_index("item", append=True), "kpi", "Table 5"),
        _rows(TABLE4.loc[hen], "heat_exchanger", "Table 4"),
    ]).set_index(["table", "unit", "item", "quantity"]).sort_index()
    ref["unit_of_measure"] = ref.index.get_level_values("quantity").map(UNITS)
    ref["note"] = ""
    ref["atol"] = nan
    ref = ref.drop(index=[("heat_exchanger", *key) for key in NOT_CALCULATED[hen]])
    # printed without a decimal
    ref.loc[("state", 2, "hp_dis", "T"), "atol"] = 0.5
    ref.loc[[("heat_exchanger", unit, "cond", "Q") for unit in (1, 2)], "atol"] = 0.5
    if hen == 1:
        ref.loc[("heat_exchanger", 1, "sc", "dT_out"), "note"] = NOTE_SC.format(16.4)
        ref.loc[("heat_exchanger", 2, "sc", "dT_out"), "note"] = NOTE_SC.format(28.9)
    if hen == 3:
        ref.loc[("heat_exchanger", 1, "dshh_ab", "Q"), "note"] = NOTE_DSHH_AB
    return ref[["value", "unit_of_measure", "source", "note", "atol"]]

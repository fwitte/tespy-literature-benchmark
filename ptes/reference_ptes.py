"""Reference of the PTES benchmark: Guan et al. (2026), Brayton pumped
thermal energy storage with molten salt and pressurised water storage.
"""
import pandas as pd

SOURCE = (
    "J. Guan, W. Han, Q. Liu, D. Han, F. Jiao (2026), Thermo-economic analysis of a "
    "Brayton-based pumped thermal energy storage system featuring dual-temperature heat "
    "storage, Applied Thermal Engineering 303, 132397, doi:10.1016/j.applthermaleng.2026.132397"
)
INDEX = ["table", "case", "item", "quantity"]

# Table 3 and section 3.1; temperatures in K, pressures in bar, power in
# kW. The inlet temperature of Table 3 (273 K) differs from
# state 5 of Table 5 (298.15 K), the state point is used.
COMMON = {
    "P_discharge": 10000.0, "T_ambient": 298.15, "p_min": 1.0,
    "eta_compressor": 0.9, "eta_expander": 0.9, "pr": 0.99, "td_min": 10.0,
    "T_salt_hot": 833.15, "T_salt_cold_min": 533.15, "p_salt": 3.0,
    "p_water_margin": 1.05,
}

# operating points of Tables 4 and 8: pressure ratios of compressor 2, 3
# and 1, intercooling coefficient; result: round trip efficiency in %.
# td_hex_2 is the temperature difference at the
# hot end of HEX 2 in K (T_w,h - T_1), the outcome of the thermal matching
# of the water in the paper. It is only printed for OPT (Table 5), the
# other points use the minimum temperature difference. salt_limit: the cold
# salt tank is at its low temperature limit. Only in HPR the air behind
# compressor 3 is hotter than that.
CASES = pd.DataFrame([
    ("opt", "Table 4", 1.5, 5.0, 7.5, 0.0, 11.0, True, 46.04),
    ("eq", "Table 4", 3.0, 3.0, 9.5, 0.25, 10.0, True, 39.81),
    ("hpr", "Table 4", 5.0, 1.5, 6.5, 1.0, 10.0, False, 39.20),
    ("mlc", "Table 8", 2.0, 4.0, 9.0, 0.0, 10.0, True, 44.29),
], columns=[
    "case", "source", "beta_d1", "beta_d2", "beta_ch", "alpha", "td_hex_2", "salt_limit", "RTE",
]).set_index("case")

# Table 5: state points of the OPT case. The temperatures of the states 1, 3,
# 5, 7, 9 and of the tanks and all air pressures are inputs or differ from
# another state by an input only.
T_OPT = {"2": 892.70, "4": 332.79, "6": 338.81, "8": 489.90, "10": 517.45, "11": 363.79}
P_OPT = {"water hot": 31.34}

# Fig. 6: electricity in kW, the powers of compressor 1 and expander 2 are
# not printed
POWER_OPT = {"EXP1": 22051, "COM2": 4464, "COM3": 21225}

# Table A3: heat duties of the OPT case in MW. HEX 4 and HEX 5 transfer the
# heat of HEX 1 and HEX 2.
HEAT_OPT = {"HEX1": 38.80, "HEX2": 17.10, "HEX3": 4.48, "HEX6": 7.23}

# Table 9: outlet temperatures of compressor 1 and compressor 3 of the MLC
# case in K
T_MLC = {"2": 926.37, "8": 458.21}

# half of the last printed digit. Model tolerances: with air as a mixture of
# nitrogen, oxygen and argon in REFPROP, the temperatures of the OPT case
# change by up to 0.007 K and the powers by up to 2.5 kW
AIR_REASON = "The paper calculates air as a mixture with REFPROP, TESPy uses the pseudo-pure air of CoolProp"
TOLERANCES = pd.DataFrame([
    ("T", 0.005, 0.0, 0.015, AIR_REASON),
    ("p", 0.005, 0.0, None, ""),
    ("power", 0.5, 0.0, 3.0, AIR_REASON),
    ("Q", 0.005, 0.0, None, ""),
    ("RTE", 0.005, 0.0, None, ""),
], columns=["quantity", "atol", "rtol", "model_atol", "reason"]).set_index("quantity").astype({"model_atol": float})

WATER_BALANCE = (
    "With the printed states the water receives 17.13 MW in HEX 5 and releases 17.11 MW in HEX 2. TESPy closes this "
    "energy balance"
)
DEVIATIONS_OPT = {
    ("states", "11", "T"): WATER_BALANCE,
    ("states", "water hot", "p"): (
        "The paper states 5 % above the saturation pressure, but 31.34 bar is only 3.6 % above the "
        "30.24 bar of 507.45 K"
    ),
    ("heat", "HEX1", "Q"): "The states of Table 5 and the net power of 10 MW give 38.83 MW",
    ("heat", "HEX2", "Q"): "The states of Table 5 and the net power of 10 MW give 17.11 MW",
    ("heat", "HEX6", "Q"): f"Follows from the temperature of state 11. {WATER_BALANCE}",
}

SALT_NOTE = (
    "The paper does not print the salt properties. TESPy uses the correlations of Zavoico (2001) for solar salt."
)
HEX_2_NOTE = (
    "The temperature difference at the hot end of heat exchanger HEX 2 is only printed for the efficiency optimum "
    "(OPT). Here it is assumed to be the minimum temperature difference of 10 K."
)
NOTES = {
    "opt": [
        SALT_NOTE,
        "The exergy flows and the exergy destruction are not compared, because the paper does not give the dead state.",
    ],
    "eq": [SALT_NOTE, HEX_2_NOTE],
    "hpr": [
        SALT_NOTE, HEX_2_NOTE,
        "The round trip efficiency is 40.27 % instead of 39.20 %, the cause is unknown. A temperature difference of "
        "27 K at the hot end of HEX 2 would give the printed value.",
    ],
    "mlc": [
        SALT_NOTE, HEX_2_NOTE,
        "The logarithmic mean temperature differences of Table 9 are not compared. In our calculation "
        "they do not fit together with the state points of the paper.",
    ],
}


def _rows(table, case, values, quantity, unit, source):
    return [(table, case, item, quantity, value, unit, source) for item, value in values.items()]


def reference(case):
    """Reference table of an operating point ("opt", "eq", "hpr", "mlc")."""
    data = CASES.loc[case]
    rows = [("performance", case, "system", "RTE", data["RTE"], "%", data["source"])]
    deviations = {}
    if case == "opt":
        rows += _rows("states", case, T_OPT, "T", "K", "Table 5")
        rows += _rows("states", case, P_OPT, "p", "bar", "Table 5")
        rows += _rows("power", case, POWER_OPT, "power", "kW", "Fig. 6")
        rows += _rows("heat", case, HEAT_OPT, "Q", "MW", "Table A3")
        deviations = DEVIATIONS_OPT
    if case == "mlc":
        rows += _rows("states", case, T_MLC, "T", "K", "Table 9")
    ref = pd.DataFrame(rows, columns=INDEX + ["value", "unit_of_measure", "source"]).set_index(INDEX)
    ref["note"] = [deviations.get((table, item, quantity), "") for table, _, item, quantity in ref.index]
    return ref

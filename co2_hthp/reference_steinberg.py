"""Reference of the CO2 high temperature heat pump benchmark: Steinberg et
al. (2025), Table 2."""
import pandas as pd

SOURCE = (
    "L. Steinberg, S. Glos et al. (2025), Analysis and design of an "
    "ultra-high temperature heat pump using CO2 providing carbon-neutral "
    "industrial heat, 6th European sCO2 Conference for Energy Systems, "
    "Delft, 2025-sCO2.eu-191, doi:10.17185/duepublico/83312"
)
INDEX = ["table", "item", "quantity"]
UNITS = {"COP": "-", "p_high": "bar"}
DEMANDS = {
    "LP steam": {"p_steam": 6.0, "T_steam": 200.0},
    "MP steam": {"p_steam": 31.0, "T_steam": 300.0},
}
# additional inputs of the versions, versions 2 and 3 have the bypass
VERSIONS = {
    "version 1": {},
    "version 2": {},
    "version 3": {"expander": "throttle", "p_high": 300.0},
}
# neither is printed, fitted to the COP and the high pressure of version 1
# with MP steam (1.564 and 254.7 bar)
CALIBRATION = {"pressure_loss": 0.044, "eta_mechanical": 0.976}
# candidates of the temperature difference at the cold end of the steam
# evaporator, the one with the highest COP is taken (versions 2 and 3)
APPROACH = (5.0, 8.0, 11.0, 15.0, 20.0)

# Table 2: COP and high pressure in bar. Left out are version 1 with MP
# steam (calibration) and the high pressure of version 3 (input)
TABLE2 = pd.DataFrame([
    ("LP steam", "version 1", "COP", 1.773), ("LP steam", "version 1", "p_high", 209.3),
    ("LP steam", "version 2", "COP", 1.912), ("LP steam", "version 2", "p_high", 154.3),
    ("LP steam", "version 3", "COP", 1.79),
    ("MP steam", "version 2", "COP", 1.76), ("MP steam", "version 2", "p_high", 153.2),
    ("MP steam", "version 3", "COP", 1.685),
], columns=[*INDEX, "value"])

_PRESSURE_LOSS = (
    "The paper estimates the pressure losses of every heat exchanger but does not print them. The model uses 4.4 % for "
    "all of them. "
)
COP_REASON = f"{_PRESSURE_LOSS}With 6.8 % instead, the COP of version 1 with LP steam changes by 0.044."
PRESSURE_NOTE = f"{_PRESSURE_LOSS}The high pressure of version 1 with LP steam is met with 6.8 %."
# half of the last printed digit
TOLERANCES = pd.DataFrame([
    ("COP", 0.0005, 0.0, 0.03, COP_REASON),
    ("p_high", 0.05, 0.0, 0.0, ""),
], columns=["quantity", "atol", "rtol", "model_atol", "reason"]).set_index("quantity")

NOTES = [
    "LP steam is process steam at 6 bar and 200 degC, MP steam at 31 bar and 300 degC.",
    "The paper prints neither the pressure losses of the heat exchangers nor the mechanical efficiency. The model uses "
    "a pressure loss of 4.4 % per passage of the working fluid and a mechanical efficiency of 0.976. Both are fitted "
    "to the COP and the high pressure of version 1 with MP steam, so these two values are not compared.",
    "The same pressure loss does not fit both steam demands: the high pressure of version 1 with LP steam is met with "
    "6.8 %.",
    "In versions 2 and 3 the paper varies the temperature differences for the highest COP. The model takes the best of "
    "five temperature differences between the working fluid and the boiling water at the cold end of the steam "
    "evaporator (5, 8, 11, 15 and 20 K).",
]


def reference():
    """Compared values, index (table, item, quantity)."""
    ref = TABLE2.copy()
    ref["unit_of_measure"] = ref["quantity"].map(UNITS)
    ref["source"] = "Table 2"
    ref["note"] = ref["quantity"].map({"p_high": PRESSURE_NOTE}).fillna("")
    return ref.set_index(INDEX).sort_index()

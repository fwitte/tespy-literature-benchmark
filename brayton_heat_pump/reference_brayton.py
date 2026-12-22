"""Reference of the Brayton heat pump benchmark: Kabat et al. (2025),
Tables 6, A2 and A3 at a heat source outlet temperature of -30 degC."""
from math import nan

import pandas as pd

SOURCE = (
    "N. Kabat, E. Jende, F. C. Yücel, P. Stathopoulos (2025), Thermodynamic "
    "analysis of a novel high-temperature heat pump cycle with inter cooled "
    "compression and reheated expansion based on the reversed Brayton cycle, "
    "International Journal of Sustainable Energy 44 (1), 2515452, "
    "doi:10.1080/14786451.2025.2515452"
)
INDEX = ["table", "item", "quantity"]
UNITS = {"T": "degC", "p": "bar", "m": "kg/s", "P_mech": "kW", "Q": "kW", "td_log": "K", "COP_total": "-"}

# Table A2: T in degC, p in bar, m in kg/s. Left out are the inputs of the
# model (temperatures of the heat sink and the heat source, low pressure,
# mass flow of the working fluid) and values that repeat along a stream
STATES = {
    "PA0-R": {
        ("1", "T"): 113, ("2", "T"): 323, ("3", "T"): 123, ("4", "T"): 38, ("5", "T"): -40, ("6", "T"): 28,
        ("2", "p"): 3.395, ("I", "m"): 0.979, ("III", "m"): 0.552,
    },
    "PA3-CCTT-R": {
        ("1", "T"): 108, ("2", "T"): 267, ("3", "T"): 117, ("4", "T"): 267, ("5", "T"): 117, ("6", "T"): 37,
        ("7", "T"): 29, ("8", "T"): 57, ("9", "T"): -54, ("10", "T"): 28,
        ("2", "p"): 2.639, ("4", "p"): 6.516, ("7", "p"): 5.834, ("I", "m"): 0.979, ("III", "m"): 0.597,
    },
}
# Table 6 (mechanical power, heat flow), Table A3 (logarithmic mean
# temperature difference), total COP of section 3.2. Left out are the heat
# flows to the heat sink (inputs) and the pressure ratios and the total
# power, which follow from the compared pressures and powers
PERFORMANCE = {
    "PA0-R": {
        ("C", "P_mech"): 158.59, ("T", "P_mech"): -56.39, ("LTHX", "Q"): 49.98, ("IHX", "Q"): 62.42,
        ("HTHX", "td_log"): 43.29, ("LTHX", "td_log"): 18.91, ("IHX", "td_log"): 9.51,
        ("cycle", "COP_total"): 1.96,
    },
    "PA3-CCTT-R": {
        ("C1", "P_mech"): 80.23, ("C2", "P_mech"): 75.76, ("T1", "P_mech"): -3.98, ("T2", "P_mech"): -53.87,
        ("LTHX1", "Q"): 13.8, ("LTHX2", "Q"): 40.20, ("IHX", "Q"): 39.44,
        ("HTHX1", "td_log"): 17.01, ("HTHX2", "td_log"): 17.01, ("LTHX1", "td_log"): 5.39,
        ("LTHX2", "td_log"): 15.50, ("IHX", "td_log"): 9.00, ("cycle", "COP_total"): 2.08,
    },
}

_AIR = (
    "The model uses the real gas equation of state of CoolProp for air. With air as an ideal gas the pressures of the "
    "model agree within 0.008 bar, the powers within 0.1 kW and the temperatures within 0.5 K."
)
_INPUTS = (
    "The rounded inputs of the paper (mass flow to 0.001 kg/s, temperature V to 1 K) and the real gas equation of "
    "state for air change this value by up to {}."
)
# half of the last printed digit. The model tolerances are the effect of the
# equation of state for air (compared with an ideal gas) and of the rounded
# inputs
TOLERANCES = pd.DataFrame([
    ("T", 0.5, 0.0, 0.7, _AIR), ("p", 0.0005, 0.0, 0.05, _AIR), ("m", 0.0005, 0.0, nan, ""),
    ("P_mech", 0.005, 0.0, 0.3, _AIR), ("Q", 0.005, 0.0, 0.1, _INPUTS.format("0.3 kW")),
    ("td_log", 0.005, 0.0, 0.4, _INPUTS.format("0.4 K")), ("COP_total", 0.005, 0.0, nan, ""),
], columns=["quantity", "atol", "rtol", "model_atol", "reason"]).set_index("quantity")
# deviations that neither the equation of state nor the rounded inputs explain
UNEXPLAINED = {
    "PA0-R": [
        ("performance", "LTHX", "Q"), ("performance", "IHX", "Q"), ("performance", "HTHX", "td_log"),
        ("performance", "LTHX", "td_log"),
    ],
    "PA3-CCTT-R": [],
}

NOTES = [
    "The pressures of Table A2 are headed bar_g in the paper. The model reads them as absolute pressures.",
    "The paper does not print a mechanical efficiency. The value of 0.99 is the ratio of the thermal to the mechanical "
    "power of the machines in Table 6.",
]
CASE_NOTES = {
    "PA0-R": [
        "The thermal power of the turbine in Table 6 (-62.42 kW) is not compared. It might be a misprint: it "
        "repeats the heat flow of the internal heat exchanger, and the states of Table A2 give 57.0 kW.",
        "The mass flow of the heat source, the heat flows of the low temperature and the internal heat exchanger and "
        "the logarithmic mean temperature differences of the high and the low temperature heat exchanger deviate more "
        "than the rounding of the paper and the properties of air explain. The cause is unknown.",
    ],
    "PA3-CCTT-R": [
        "The mass flow of the heat source is 0.0009 kg/s above the printed value, slightly more than the rounding of "
        "the print. The cause is unknown.",
    ],
}


def reference(cycle):
    """Compared values of one cycle, index (table, item, quantity)."""
    rows = [("states", *key, value) for key, value in STATES[cycle].items()]
    rows += [("performance", *key, value) for key, value in PERFORMANCE[cycle].items()]
    ref = pd.DataFrame(rows, columns=INDEX + ["value"])
    ref["unit_of_measure"] = ref["quantity"].map(UNITS)
    ref["source"] = [
        "Table A2" if table == "states" else "Table A3" if quantity == "td_log"
        else "section 3.2" if quantity == "COP_total" else "Table 6"
        for table, quantity in zip(ref["table"], ref["quantity"])
    ]
    ref["note"] = ""
    ref = ref.set_index(INDEX).sort_index()
    ref["atol"] = nan
    ref["model_atol"] = nan
    if cycle == "PA3-CCTT-R":
        # printed with one decimal
        ref.loc[("performance", "LTHX1", "Q"), "atol"] = 0.05
    # only the rounding of the heat flows and temperature differences
    ref.loc[UNEXPLAINED[cycle], "model_atol"] = 0.005
    return ref[["value", "unit_of_measure", "source", "note", "atol", "model_atol"]]

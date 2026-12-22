"""Published values of Bahrampoury, Behbahaninia (2017), Thermodynamic
optimization and thermoeconomic analysis of four double pressure Kalina
cycles driven from Kalina cycle system 11, Energy Conversion and Management
152, 110-123.

State tables 4 (KCS 11), 5 (KCS 111a) and 6 (KCS 112a, 112b) and the
results of Table 7 at the base condition of Table 3, the decision variables
of the optima (Table 8) and their results (Table 9).

:py:func:`base_reference` and :py:func:`optimum_reference` return one row
per value with the index (table, point, item, quantity): table "state" with
the stream as item, "performance" with the cycle as item. The point is the
flue gas inlet temperature in K.
"""
from math import nan

import pandas as pd

SOURCE = (
    "Bahrampoury, Behbahaninia (2017), Thermodynamic optimization and "
    "thermoeconomic analysis of four double pressure Kalina cycles driven "
    "from Kalina cycle system 11, Energy Conversion and Management 152, "
    "110-123, doi:10.1016/j.enconman.2017.09.046"
)
INDEX = ["table", "point", "item", "quantity"]
BASE_POINT = "413.15"

# Tables 4 to 6: T in K, NH3 mass fraction, p in kPa, m in kg/s
STATES = {
    "KCS11": {
        "1": (380.55, 0.6, 1500, 0.3), "2": (380.55, 0.938, 1500, 0.128), "3": (380.55, 0.350, 1500, 0.172),
        "4": (351.88, 0.938, 695.44, 0.128), "5": (316.32, 0.350, 1500, 0.172),
        "6": (316.44, 0.350, 695.44, 0.172), "7": (342.93, 0.6, 695.44, 0.3), "8": (308.15, 0.6, 695.44, 0.3),
        "9": (308.32, 0.6, 1500, 0.3), "10": (338.18, 0.6, 1500, 0.3), "11": (338.18, 0.6, 1500, 0.3),
        "12": (413.15, nan, 100, 3), "13": (346.18, nan, 100, 3), "14": (346.18, nan, 100, 3),
    },
    "KCS111a": {
        "1": (362.13, 0.6, 1500, 0.3), "2": (362.13, 0.975, 1500, 0.092), "3": (362.13, 0.434, 1500, 0.208),
        "4": (397, 0.975, 1500, 0.092), "5": (395.54, 0.352, 2500, 0.177), "6": (339.89, 0.6, 1500, 0.3),
        "7": (362.37, 0.434, 2500, 0.207), "8": (316.32, 0.352, 2500, 0.177),
        "9": (316.59, 0.352, 695.44, 0.177), "10": (340.98, 0.6, 695.44, 0.3),
        "11": (405.15, 0.434, 2500, 0.208), "12": (405.15, 0.910, 2500, 0.031),
        "13": (405.15, 0.352, 2500, 0.177), "14": (346.65, 0.959, 695.44, 0.123),
        "15": (308.15, 0.6, 695.44, 0.3), "16": (308.32, 0.6, 1500, 0.3), "17": (339.89, 0.6, 1500, 0.3),
        "18": (413.15, nan, 100, 3), "19": (386.69, nan, 100, 3), "20": (347.89, nan, 100, 3),
        "21": (347.89, nan, 100, 3),
    },
    "KCS112a": {
        "1": (364.52, 0.6, 1500, 0.15), "2": (364.52, 0.972, 1500, 0.049), "3": (364.52, 0.422, 1500, 0.101),
        "4": (397.2, 0.972, 1500, 0.049), "5": (395.22, 0.351, 2500, 0.083), "6": (385.20, 0.351, 1500, 0.083),
        "7": (373.70, 0.390, 1500, 0.185), "8": (330.44, 0.390, 1500, 0.185),
        "9": (330.56, 0.390, 695.44, 0.185), "10": (341.02, 0.6, 695.44, 0.3),
        "11": (405.15, 0.6, 2500, 0.15), "12": (405.15, 0.909, 2500, 0.067), "13": (405.15, 0.351, 2500, 0.083),
        "14": (351.89, 0.935, 695.44, 0.115), "15": (308.15, 0.6, 695.44, 0.3), "16": (308.32, 0.6, 1500, 0.3),
        "17": (337.09, 0.6, 1500, 0.3), "18": (337.09, 0.6, 1500, 0.15), "19": (337.35, 0.6, 2500, 0.15),
        "20": (413.15, nan, 100, 3), "21": (372.52, nan, 100, 3), "22": (347.55, nan, 100, 3),
        "23": (347.55, nan, 100, 3),
    },
    "KCS112b": {
        "1": (371.17, 0.6, 1500, 0.15), "2": (371.17, 0.960, 1500, 0.055), "3": (371.17, 0.391, 1500, 0.095),
        "4": (364.50, 0.6, 1500, 0.15), "5": (372.50, 0.351, 2500, 0.083), "6": (372.62, 0.351, 1500, 0.083),
        "7": (371.96, 0.372, 1500, 0.178), "8": (321.78, 0.372, 1500, 0.178),
        "9": (321.90, 0.372, 695.44, 0.178), "10": (340.88, 0.6, 695.44, 0.3),
        "11": (405.15, 0.6, 2500, 0.15), "12": (405.15, 0.909, 2500, 0.067), "13": (405.15, 0.351, 2500, 0.083),
        "14": (350.32, 0.932, 695.44, 0.122), "15": (308.15, 0.6, 695.44, 0.3), "16": (308.32, 0.6, 1500, 0.3),
        "17": (337.09, 0.6, 1500, 0.3), "18": (337.09, 0.6, 1500, 0.15), "19": (337.35, 0.6, 2500, 0.15),
        "20": (413.15, nan, 100, 3), "21": (372.50, nan, 100, 3), "22": (347.55, nan, 100, 3),
        "23": (347.55, nan, 100, 3),
    },
}
STATE_TABLE = {"KCS11": "Table 4", "KCS111a": "Table 5", "KCS112a": "Table 6", "KCS112b": "Table 6"}
# Compared values of the state tables: the ones that follow from the energy and species balances or from the property
# model. Not compared are the inputs, values that repeat along a stream (pressure, composition, mass flow),
# temperatures that follow from another one by the pinch of 8 K, and the outlet states of the economizer (11 and 13 of
# KCS 11, 17 and 21 of KCS 111, 23 of KCS 112), which has no duty in the tables and is part of the evaporator here.
COMPARED = {
    "KCS11": {"T": "1 4 6 7 9 10", "xi": "2 3", "m": "2", "p": "8"},
    "KCS111a": {"T": "1 5 6 7 9 10 14 16 19", "xi": "2 3 12 13 14", "m": "2 12", "p": "15"},
    "KCS112a": {"T": "1 5 6 7 8 9 10 14 16 17 19 22", "xi": "2 3 7 12 13 14", "m": "2 12", "p": "15"},
    "KCS112b": {"T": "1 4 6 7 8 9 10 14 16 17 19 22", "xi": "2 3 7 12 13 14", "m": "2 12", "p": "15"},
}

# Table 7, base condition: net power and heat input in W. The thermal efficiency is their ratio, the exergy efficiency
# needs a dead state the paper does not give.
BASE_PERFORMANCE = {
    "KCS11": (13195.714, 211831.1),
    "KCS111a": (14795.25, 205725.4),
    "KCS112a": (16580.88, 207676.4),
    "KCS112b": (16978.71, 207534.3),
}
PERFORMANCE_QUANTITIES = ("W_net", "Q")

# Table 8, optimum decision variables per flue gas inlet temperature: NH3
# mass fraction and mass flow of the basic stream, medium and high pressure
# in kPa, split ratio
OPTIMUM_INPUTS = {
    "383.15": {
        "KCS11": (0.788, 0.198, 2406.2, nan, nan), "KCS111a": (0.7183, 0.4876, 1272.6, 2212.9, nan),
        "KCS112a": (0.698575, 0.323629, 1096.67883, 2168.0506, 0.648095),
        "KCS112b": (0.5943, 0.4186, 1124.7, 1806.4, 0.4382),
    },
    "413.15": {
        "KCS11": (0.786, 0.219, 3251.801, nan, nan), "KCS111a": (0.8376, 0.3955, 1749.5, 3434.6, nan),
        "KCS112a": (0.716, 0.332, 1389.50, 2550.4, 0.568),
        "KCS112b": (0.766, 0.393, 1595.76, 2925.428, 0.451),
    },
    "443.15": {
        "KCS11": (0.788237, 0.30233, 3879.482, nan, nan), "KCS111a": (0.7763, 0.4649, 1712.7, 3610.6, nan),
        "KCS112a": (0.7360744, 0.370585, 1528.94, 3268.47, 0.515551),
        "KCS112b": (0.582256, 0.566176, 1576.444, 2798.933, 0.368219),
    },
}
# Table 9, results at the optimum: net power and heat input in W
OPTIMUM_PERFORMANCE = {
    "383.15": {
        "KCS11": (8391.867, 115556.3), "KCS111a": (8800.5, 168336),
        "KCS112a": (9446.11, 185762.2), "KCS112b": (9498.6, 156553),
    },
    "413.15": {
        "KCS11": (17570.78, 175629), "KCS111a": (20445, 249663),
        "KCS112a": (19465, 256378),
        "KCS112b": (21719.71, 262935.8),
    },
    "443.15": {
        "KCS11": (29784.02, 261742.8), "KCS111a": (31965, 335128),
        "KCS112a": (32841.28, 357784.4), "KCS112b": (32182.43, 318297.6),
    },
}

UNITS = {"T": "K", "xi": "-", "p": "kPa", "m": "kg/s", "W_net": "W", "Q": "W"}

# atol: half the last printed digit. The model tolerances cover the property models: the paper uses REFPROP 9.1 with
# "Ammonia (Lemmon)", TESPy IAPWS G4-01.
PROPERTIES = "The paper uses REFPROP 9.1, TESPy the IAPWS G4-01 formulation for ammonia-water."
BASE_TOLERANCES = pd.DataFrame([
    ("T", 0.005, 1.2, 0.0, f"{PROPERTIES} The bubble temperatures of G4-01 are about 1 K higher."),
    ("xi", 0.0005, 0.008, 0.0, (
        f"{PROPERTIES} At the same temperature and pressure (separator 2, 405.15 K and 2500 kPa) the ammonia mass "
        "fraction of G4-01 is 0.008 higher in the liquid and 0.006 higher in the vapor."
    )),
    ("m", 0.0005, 0.0025, 0.0, (
        "Follows from the ammonia mass fractions in the separator: 0.008 more in the liquid reduces the vapor flow by "
        "0.0023 kg/s."
    )),
    ("p", 0.005, 0.0, 0.032, f"{PROPERTIES} The bubble pressure at 308.15 K of G4-01 is 3 % lower."),
    ("W_net", 0.005, 0.0, 0.03, (
        f"{PROPERTIES} The 3 % lower condensation pressure of G4-01 alone increases the net power by 3 to 4 %."
    )),
    ("Q", 0.05, 0.0, 0.015, (
        f"{PROPERTIES} The flue gas leaves the evaporator about 1 K warmer, because the bubble temperature of the "
        "working fluid at the pinch is higher."
    )),
], columns=["quantity", "atol", "model_atol", "model_rtol", "reason"]).set_index("quantity")
OPTIMUM_TOLERANCES = pd.DataFrame([
    ("W_net", 0.005, 0.0, 0.02, (
        f"{PROPERTIES} At the base condition the two differ by 3 % in the condensation pressure, which alone changes "
        "the net power by 3 to 4 %."
    )),
    ("Q", 0.05, 0.0, 0.0, ""),
], columns=["quantity", "atol", "model_atol", "model_rtol", "reason"]).set_index("quantity")
# outlet temperature of the turbine: stream and tolerance in K
TURBINE_OUTLET = {"KCS11": "4", "KCS111a": "14", "KCS112a": "14", "KCS112b": "14"}
TURBINE_OUTLET_TOLERANCE = 1.6
TURBINE_OUTLET_NOTE = (
    "The turbine expands to the bubble pressure at the condenser outlet, which is 3 % lower with IAPWS G4-01 than with "
    "REFPROP 9.1. With the pressure of the paper the temperature is 1.1 K higher. Another 0.3 to 0.4 K are the "
    "difference of the two formulations for the same inlet states and outlet pressure."
)

PROPERTY_NOTE = (
    "The paper uses REFPROP 9.1, TESPy the IAPWS G4-01 formulation for ammonia-water. With it the bubble pressure at "
    "the condenser outlet is 674 kPa instead of 695 kPa and the ammonia mass fractions of the separators differ by up "
    "to 0.008."
)
ECONOMIZER_NOTE = (
    "The economizer has no duty in the state tables of the paper. It is part of the evaporator here and its outlet "
    "states are not compared."
)
TURBINE_NOTE = (
    "For the turbine with two inlets the paper takes the isentropic outlet state from the mixed entropy of both "
    "inlets. The two separate expansions used here give about 0.4 % less power."
)
REGENERATOR_NOTE = (
    "In Table 6 no temperature difference of 8 K appears in the low temperature regenerator. Instead its cold outlet "
    "is saturated liquid, which is specified here."
)
BASE_NOTES = {
    "KCS11": [PROPERTY_NOTE, ECONOMIZER_NOTE],
    "KCS111a": [
        PROPERTY_NOTE, ECONOMIZER_NOTE, TURBINE_NOTE,
        "The temperature difference at the pinch of the low pressure evaporator hardly depends on the evaporator "
        "outlet temperature T1: it stays between 7.7 and 8.2 K for T1 from 356 to 368 K. With the property model used "
        "here the specified 8 K is met at two temperatures, 358.9 K and 367.7 K, on both sides of the 362.1 K in the "
        "paper. The model finds 367.7 K. The values that follow from T1 deviate as well.",
    ],
    "KCS112a": [PROPERTY_NOTE, ECONOMIZER_NOTE, TURBINE_NOTE, REGENERATOR_NOTE],
    "KCS112b": [PROPERTY_NOTE, ECONOMIZER_NOTE, TURBINE_NOTE, REGENERATOR_NOTE],
}
OPTIMUM_NOTES = [
    PROPERTY_NOTE,
    "With the inputs of the optima the smallest temperature difference of both heat exchangers lies inside them, "
    "not at their ends. It is found with heat exchangers divided into sections.",
    "The heat input is 1 to 3 % higher than in the paper. The cause is unknown: at the base condition it is "
    "0.6 % lower with the same model, and neither the number of sections nor the position of the pinch in the "
    "regenerator changes it.",
]
# values of KCS 111a that follow from the temperature of state 1
KCS111A_T1_NOTE = (
    "Follows from the evaporator outlet temperature T1. The pinch of 8 K is met at T1 = 358.9 K and 367.7 K, the paper "
    "gives 362.1 K and the model finds 367.7 K."
)
KCS111A_NET_POWER_NOTE = f"{KCS111A_T1_NOTE} With the paper's T1 the net power is 2.6 % higher than in the paper."
KCS111A_T1_VALUES = [
    ("state", "1", "T"), ("state", "7", "T"), ("state", "19", "T"), ("state", "2", "m"), ("state", "12", "m"),
    ("state", "3", "xi"), ("performance", "KCS111a", "W_net"),
]


def _rows(table, point, values, source):
    ref = pd.DataFrame(values, columns=["item", "quantity", "value"])
    ref["table"], ref["point"] = table, point
    ref["unit_of_measure"] = ref["quantity"].map(UNITS)
    ref["source"] = source
    ref["note"] = ""
    return ref.set_index(INDEX)


def _performance_rows(cycle, point, values, source):
    rows = [(cycle, quantity, value) for quantity, value in zip(PERFORMANCE_QUANTITIES, values)]
    return _rows("performance", point, rows, source)


def base_reference(cycle):
    """State table and Table 7 of a cycle at the base condition."""
    columns = ("T", "xi", "p", "m")
    rows = [
        (state, quantity, STATES[cycle][state][columns.index(quantity)])
        for quantity, states in COMPARED[cycle].items() for state in states.split()
    ]
    ref = pd.concat([
        _rows("state", BASE_POINT, rows, STATE_TABLE[cycle]),
        _performance_rows(cycle, BASE_POINT, BASE_PERFORMANCE[cycle], "Table 7"),
    ]).sort_index()
    turbine_outlet = ("state", BASE_POINT, TURBINE_OUTLET[cycle], "T")
    ref["model_atol"] = nan
    ref.loc[turbine_outlet, ["model_atol", "note"]] = [TURBINE_OUTLET_TOLERANCE, TURBINE_OUTLET_NOTE]
    if cycle == "KCS111a":
        for table, item, quantity in KCS111A_T1_VALUES:
            note = KCS111A_NET_POWER_NOTE if quantity == "W_net" else KCS111A_T1_NOTE
            ref.loc[(table, BASE_POINT, item, quantity), "note"] = note
    return ref


def optimum_reference(cycle):
    """Table 9 of a cycle at the three flue gas inlet temperatures."""
    ref = pd.concat([
        _performance_rows(cycle, point, OPTIMUM_PERFORMANCE[point][cycle], "Table 9")
        for point in OPTIMUM_PERFORMANCE
    ])
    return ref.sort_index()

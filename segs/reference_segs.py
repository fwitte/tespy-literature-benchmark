"""Published values of F. Lippke (1995), Simulation of the Part-Load Behavior
of a 30 MWe SEGS Plant, Sandia report SAND95-1293, doi:10.2172/95571.

The report models the power block of a 30 MWe SEGS plant (Kramer Junction)
with the code EASY and prints three complete heat balances of that model:

- Fig. 4 (p. 8): 100 % solar load, the design case "VP4" (35 MWe gross),
- Fig. 8 (p. 18): part load "VP3" (31.8 MWe gross, about 91 %),
- Fig. 9 (p. 19): part load "VP2" (23.7 MWe gross, about 68 %).

The values are labels in scanned figures (mass flow and enthalpy above the
line, pressure and temperature below), read from renders of the pages at
260 dpi. The stream names follow the model of Fig. 2 of the report.

:py:func:`design_reference` and :py:func:`part_load_reference` return the
compared values of one operating point, one row per value with the index
(table, point, item, quantity).
"""
from math import nan

import pandas as pd

SOURCE = (
    "F. Lippke (1995), Simulation of the Part-Load Behavior of a 30 MWe SEGS "
    "Plant, Sandia National Laboratories, SAND95-1293, doi:10.2172/95571"
)
INDEX = ["table", "point", "item", "quantity"]

COLUMNS = ["point", "stream", "m", "h", "p", "T"]
# m in kg/s, h in kJ/kg, p in bar, T in degC. The enthalpies are not compared,
# see DESIGN_RESULTS. The steam generator outlet of
# Figs. 8 and 9 prints 2000.0 kJ/kg, which does not fit together with the
# oil side energy balance of the same figures (about 2725 kJ/kg, saturated
# vapor): left out.
STREAMS = pd.DataFrame([
    # Fig. 4, water and steam
    ("VP4", "feedwater", 38.80, 1014.0, 103.60, 234.80),
    ("VP4", "preheater_out", 38.80, 1086.0, 103.40, 250.00),
    ("VP4", "boiler_out", 38.80, 2721.6, 103.40, 313.40),
    ("VP4", "main_steam", 38.80, 3005.0, 100.00, 371.00),
    ("VP4", "leak_1", 0.16, 3005.0, 100.00, 371.00),
    ("VP4", "hp_bleed_1", 2.90, 2807.0, 33.61, 241.60),
    ("VP4", "hp_exhaust", 35.74, 2710.0, 18.58, 208.70),
    ("VP4", "hp_bleed_2", 2.58, 2710.0, 18.58, 208.70),
    ("VP4", "cold_reheat", 33.16, 2710.0, 18.58, 208.70),
    ("VP4", "hot_reheat", 33.16, 3190.0, 17.10, 371.00),
    ("VP4", "leak_2", 0.30, 3190.0, 17.10, 371.00),
    ("VP4", "lp_bleed_1", 2.10, 3016.0, 7.98, 280.40),
    ("VP4", "tank_steam", 2.25, 3015.0, 7.98, 280.00),
    ("VP4", "lp_bleed_2", 1.76, 2798.0, 2.73, 166.80),
    ("VP4", "lp_bleed_3", 1.61, 2624.0, 0.96, 98.57),
    ("VP4", "lp_bleed_4", 0.74, 2460.0, 0.29, 68.09),
    ("VP4", "lp_preheater_1_steam", 1.04, 2670.0, 0.29, 92.17),
    ("VP4", "exhaust", 26.65, 2348.0, 0.08, 41.53),
    ("VP4", "condensate", 31.06, 174.1, 0.08, 41.53),
    ("VP4", "condensate_pump_out", 31.06, 179.9, 14.76, 42.67),
    ("VP4", "lp_preheater_1_out", 31.06, 271.7, 10.00, 64.72),
    ("VP4", "lp_preheater_2_out", 31.06, 399.0, 8.70, 95.11),
    ("VP4", "lp_preheater_3_out", 31.06, 532.6, 7.40, 126.70),
    ("VP4", "tank_out", 38.80, 708.9, 7.40, 167.20),
    ("VP4", "feed_pump_out", 38.80, 731.5, 125.00, 171.40),
    ("VP4", "hp_preheater_1_out", 38.80, 872.5, 112.00, 203.60),
    ("VP4", "hp_drain_2", 2.90, 914.5, 20.50, 213.60),
    ("VP4", "hp_drain_1", 5.48, 760.1, 9.86, 179.30),
    ("VP4", "lp_drain_3", 1.76, 440.7, 1.21, 105.10),
    ("VP4", "lp_drain_2", 3.37, 313.1, 0.38, 74.74),
    ("VP4", "lp_drain_1", 4.41, 221.5, 0.14, 52.87),
    # Fig. 4, heat transfer fluid and cooling water
    ("VP4", "htf_in", 364.58, 818.40, 12.80, 391.00),
    ("VP4", "htf_superheater_out", 316.63, 783.60, 12.20, 378.60),
    ("VP4", "htf_boiler_out", 316.63, 583.20, 10.70, 301.40),
    ("VP4", "htf_preheater_out", 316.63, 574.40, 9.80, 297.80),
    ("VP4", "htf_reheater_out", 47.96, 485.90, 12.60, 260.00),
    ("VP4", "cooling_water_in", 1119.3, nan, nan, 25.50),
    ("VP4", "cooling_water_out", 1119.3, nan, nan, 38.00),
    # Fig. 8, water and steam
    ("VP3", "feedwater", 35.14, 996.7, 103.00, 231.00),
    ("VP3", "preheater_out", 35.14, 1071.0, 102.80, 246.90),
    ("VP3", "boiler_out", 35.14, nan, 102.80, 313.00),
    ("VP3", "main_steam", 35.14, 3005.0, 100.00, 371.20),
    ("VP3", "leak_1", 0.16, 3005.0, 100.00, 371.20),
    ("VP3", "hp_bleed_1", 2.58, 2807.0, 30.45, 236.10),
    ("VP3", "hp_exhaust", 32.41, 2709.0, 16.77, 203.70),
    ("VP3", "hp_bleed_2", 2.33, 2709.0, 16.77, 203.70),
    ("VP3", "cold_reheat", 30.08, 2709.0, 16.77, 203.70),
    ("VP3", "hot_reheat", 30.08, 3194.0, 15.55, 371.20),
    ("VP3", "leak_2", 0.25, 3194.0, 15.55, 371.20),
    ("VP3", "lp_bleed_1", 1.72, 3019.0, 7.28, 281.10),
    ("VP3", "tank_steam", 1.88, 3018.0, 7.28, 280.50),
    ("VP3", "lp_bleed_2", 1.66, 2801.0, 2.49, 167.30),
    ("VP3", "lp_bleed_3", 1.46, 2627.0, 0.88, 96.03),
    ("VP3", "lp_bleed_4", 0.68, 2463.0, 0.26, 66.06),
    ("VP3", "lp_preheater_1_steam", 0.93, 2657.0, 0.26, 85.03),
    ("VP3", "exhaust", 24.31, 2354.0, 0.08, 40.49),
    ("VP3", "condensate", 28.36, 169.8, 0.08, 40.49),
    ("VP3", "condensate_pump_out", 28.36, 175.1, 12.97, 41.55),
    ("VP3", "lp_preheater_1_out", 28.36, 265.3, 9.00, 63.22),
    ("VP3", "lp_preheater_2_out", 28.36, 391.6, 7.92, 93.36),
    ("VP3", "lp_preheater_3_out", 28.36, 529.9, 6.84, 126.10),
    ("VP3", "tank_out", 35.14, 695.0, 6.84, 164.00),
    ("VP3", "feed_pump_out", 35.14, 717.3, 120.50, 168.10),
    ("VP3", "hp_preheater_1_out", 35.14, 857.6, 109.80, 200.30),
    ("VP3", "hp_drain_2", 2.58, 910.4, 20.14, 212.70),
    ("VP3", "hp_drain_1", 4.90, 758.9, 9.80, 179.00),
    ("VP3", "lp_drain_3", 1.66, 433.7, 1.14, 103.40),
    ("VP3", "lp_drain_2", 3.12, 313.3, 0.38, 74.79),
    ("VP3", "lp_drain_1", 4.05, 220.4, 0.14, 52.62),
    # Fig. 8, heat transfer fluid and cooling water
    ("VP3", "htf_in", 328.76, 818.40, 12.24, 391.00),
    ("VP3", "htf_superheater_out", 285.93, 783.60, 11.75, 378.60),
    ("VP3", "htf_boiler_out", 285.93, 580.60, 10.53, 300.30),
    ("VP3", "htf_preheater_out", 285.93, 571.40, 9.80, 296.60),
    ("VP3", "htf_reheater_out", 42.84, 478.30, 12.08, 256.70),
    ("VP3", "cooling_water_in", 1131.8, nan, nan, 25.50),
    ("VP3", "cooling_water_out", 1131.8, nan, nan, 36.97),
    # Fig. 9, water and steam
    ("VP2", "feedwater", 26.00, 938.6, 101.60, 218.40),
    ("VP2", "preheater_out", 26.00, 1023.0, 101.50, 236.70),
    ("VP2", "boiler_out", 26.00, nan, 101.50, 312.10),
    ("VP2", "main_steam", 26.00, 3007.0, 100.00, 371.60),
    ("VP2", "leak_1", 0.12, 3007.0, 100.00, 371.60),
    ("VP2", "hp_bleed_1", 1.82, 2808.0, 22.56, 221.30),
    ("VP2", "hp_exhaust", 24.06, 2710.0, 12.36, 189.30),
    ("VP2", "hp_bleed_2", 1.55, 2710.0, 12.36, 189.30),
    ("VP2", "cold_reheat", 22.52, 2710.0, 12.36, 189.30),
    ("VP2", "hot_reheat", 22.52, 3201.0, 11.68, 371.60),
    ("VP2", "leak_2", 0.18, 3201.0, 11.68, 371.60),
    ("VP2", "lp_bleed_1", 0.96, 3028.0, 5.53, 283.00),
    ("VP2", "tank_steam", 1.08, 3026.0, 5.53, 281.90),
    ("VP2", "lp_bleed_2", 1.39, 2807.0, 1.88, 168.30),
    ("VP2", "lp_bleed_3", 1.06, 2633.0, 0.67, 88.65),
    ("VP2", "lp_bleed_4", 0.44, 2473.0, 0.20, 60.28),
    ("VP2", "lp_preheater_1_steam", 0.63, 2687.0, 0.20, 100.50),
    ("VP2", "exhaust", 18.48, 2375.0, 0.07, 37.78),
    ("VP2", "condensate", 21.56, 158.4, 0.07, 37.78),
    ("VP2", "condensate_pump_out", 21.56, 162.8, 8.89, 38.70),
    ("VP2", "lp_preheater_1_out", 21.56, 245.3, 6.60, 58.49),
    ("VP2", "lp_preheater_2_out", 21.56, 365.8, 5.97, 87.26),
    ("VP2", "lp_preheater_3_out", 21.56, 520.5, 5.34, 123.90),
    ("VP2", "tank_out", 26.00, 653.1, 5.34, 154.40),
    ("VP2", "feed_pump_out", 26.00, 677.2, 111.20, 159.00),
    ("VP2", "hp_preheater_1_out", 26.00, 803.4, 105.40, 188.10),
    ("VP2", "hp_drain_2", 1.82, 877.4, 17.42, 205.50),
    ("VP2", "hp_drain_1", 3.37, 744.5, 9.08, 175.70),
    ("VP2", "lp_drain_3", 1.39, 409.6, 0.93, 97.69),
    ("VP2", "lp_drain_2", 2.45, 307.5, 0.36, 73.42),
    ("VP2", "lp_drain_1", 3.07, 214.9, 0.13, 51.30),
    # Fig. 9, heat transfer fluid and cooling water
    ("VP2", "htf_in", 240.89, 818.40, 11.12, 391.00),
    ("VP2", "htf_superheater_out", 210.31, 783.50, 10.86, 378.60),
    ("VP2", "htf_boiler_out", 210.31, 573.10, 10.20, 297.20),
    ("VP2", "htf_preheater_out", 210.31, 562.60, 9.80, 292.90),
    ("VP2", "htf_reheater_out", 30.57, 456.20, 11.04, 246.80),
    ("VP2", "cooling_water_in", 1131.8, nan, nan, 25.50),
    ("VP2", "cooling_water_out", 1131.8, nan, nan, 34.39),
], columns=COLUMNS).set_index(["point", "stream"])

# shaft power of all turbine stages and gross electric power (generator
# efficiency 97 %) in kW
POWER = pd.DataFrame([
    ("VP4", 36067, 34985), ("VP3", 32804, 31820), ("VP2", 24413, 23681),
], columns=["point", "P_shaft", "P_el"]).set_index("point")

# Table 3 (p. 7): turbine stages at design: inlet mass flow in kg/s, inlet
# and outlet pressure in bar, isentropic efficiency, power in kW
TURBINE_DESIGN = pd.DataFrame([
    ("hp_turbine_1", 38.6415, 100.0, 33.61, 0.8376, 7643.538),
    ("hp_turbine_2", 35.7326, 33.61, 18.58, 0.8463, 3480.355),
    ("lp_turbine_1", 32.8068, 17.10, 7.977, 0.8623, 5730.183),
    ("lp_turbine_2", 30.7936, 7.977, 2.728, 0.9170, 6697.607),
    ("lp_turbine_3", 29.0324, 2.728, 0.9625, 0.9352, 5045.830),
    ("lp_turbine_4", 27.4158, 0.9625, 0.2868, 0.8800, 4505.279),
    ("lp_turbine_5", 26.6117, 0.2868, 0.08, 0.6445, 2979.683),
], columns=["stage", "m_in", "p_in", "p_out", "eta_s", "P"]).set_index("stage")

# Table 3 (p. 7): heat transfer capability A * k0 of the heat exchangers at
# design in kW/K (steam generator: 2699.1843 m2 with k0 = 1 kW/m2K)
UA_DESIGN = pd.DataFrame([
    ("oil_preheater", 48.8084), ("boiler", 2699.1843), ("superheater", 282.2158),
    ("reheater", 478.9268), ("hp_preheater_1", 839.8529), ("hp_preheater_2", 663.1151),
    ("lp_preheater_1", 456.7598), ("lp_preheater_2", 642.3171), ("lp_preheater_3", 191.7188),
    ("condenser", 7418.6914),
], columns=["heat_exchanger", "UA"]).set_index("heat_exchanger")

# Results compared with the labels of the figures, by quantity. Inputs and
# values that repeat another one are left out: the same flow or pressure along
# a line, the drain flows (sums of the extractions) and the enthalpies (they
# repeat pressure and temperature or the flows). The oil side pressures are
# not modelled.
DESIGN_RESULTS = {
    "m": [
        "hp_bleed_1", "hp_bleed_2", "lp_bleed_1", "lp_bleed_2", "lp_bleed_3", "lp_bleed_4", "exhaust", "condensate",
        "htf_superheater_out", "htf_reheater_out",
    ],
    "T": [
        "boiler_out", "hp_bleed_1", "lp_bleed_1", "tank_steam", "lp_bleed_2", "lp_preheater_1_steam", "tank_out",
        "htf_superheater_out", "htf_boiler_out", "cooling_water_out",
    ],
}
PART_LOAD_RESULTS = {
    "m": ["main_steam"] + DESIGN_RESULTS["m"],
    "T": [
        "preheater_out", "boiler_out", "main_steam", "hp_bleed_1", "hp_exhaust", "lp_bleed_1", "tank_steam",
        "lp_bleed_2", "lp_bleed_3", "lp_bleed_4", "lp_preheater_1_steam", "exhaust", "condensate_pump_out",
        "lp_preheater_1_out", "lp_preheater_2_out", "lp_preheater_3_out", "tank_out", "feed_pump_out",
        "hp_preheater_1_out", "feedwater", "hp_drain_2", "hp_drain_1", "lp_drain_3", "lp_drain_2", "lp_drain_1",
        "htf_superheater_out", "htf_boiler_out", "htf_preheater_out", "htf_reheater_out", "cooling_water_out",
    ],
    "p": [
        "boiler_out", "hp_bleed_1", "hp_exhaust", "hot_reheat", "lp_bleed_1", "lp_bleed_2", "lp_bleed_3",
        "lp_bleed_4", "exhaust", "condensate_pump_out", "lp_preheater_1_out", "lp_preheater_2_out", "tank_out",
        "feed_pump_out", "hp_preheater_1_out", "feedwater", "hp_drain_2", "hp_drain_1", "lp_drain_3", "lp_drain_2",
        "lp_drain_1",
    ],
}

UNITS = {"m": "kg/s", "p": "bar", "T": "degC", "P_shaft": "kW", "UA": "kW/K"}
STEAM_REASON = (
    "steam properties: the code of the report gives up to 2.6 kJ/kg (0.7 K) more than IAPWS-95 at the main steam state"
)
FLOW_REASON = (
    "Fig. 4 and Table 3 of the report differ by up to 0.14 % in the large and 0.07 kg/s in the small flows, the model "
    "uses the values of the figure"
)
# rounding: last printed digit, for pressures and temperatures from 100 on
# one decimal (see _rounding)
TOLERANCES = pd.DataFrame([
    ("m", 0.005, 0.0, 0.04, 0.003, FLOW_REASON),
    ("p", 0.005, 0.0, 0.006, 0.003, "follows from the small differences of the flows"),
    ("T", 0.005, 0.0, 0.5, 0.0, STEAM_REASON),
    ("P_shaft", 0.5, 0.0, 0.5, 0.0, ""),
    ("UA", 0.00005, 0.0, 0.0, 0.01, STEAM_REASON),
], columns=["quantity", "atol", "rtol", "model_atol", "model_rtol", "reason"]).set_index("quantity")

BLEED_NOTE = (
    "steam properties: the code of the report gives 1.9 to 2.6 kJ/kg more than IAPWS-95 at the main steam state and "
    "1.0 to 1.4 kJ/kg less at this extraction, together 0.8 to 1.2 K"
)
MIXTURE_NOTE = (
    "mixture of two small flows, extraction 4 and leakage 2: the rounding of their printed values alone changes the "
    "temperature by about 4 K"
)
COOLING_NOTE = (
    "the report prints two design flows of the cooling water, with 1133.7 kg/s (Table 3) instead of 1119.3 kg/s "
    "(Fig. 4) the difference disappears"
)
PUMP_NOTE = (
    "simplification of the model: pump and control valve are one component, the higher head and power of the constant "
    "speed pump at low flow are missing"
)
# model tolerances of single values: (point, stream, quantity) to tolerance
# and its reason
MODEL_TOLERANCES = {
    ("VP4", "hp_bleed_1", "T"): (1.2, BLEED_NOTE),
    ("VP3", "hp_bleed_1", "T"): (1.2, BLEED_NOTE),
    ("VP2", "hp_bleed_1", "T"): (1.2, BLEED_NOTE),
    ("VP2", "lp_preheater_1_steam", "T"): (5.0, MIXTURE_NOTE),
    ("VP3", "exhaust", "T"): (0.2, COOLING_NOTE),
    ("VP2", "exhaust", "T"): (0.2, COOLING_NOTE),
    ("VP3", "lp_drain_1", "T"): (0.2, COOLING_NOTE),
    ("VP2", "lp_drain_1", "T"): (0.2, COOLING_NOTE),
    ("VP3", "condensate_pump_out", "T"): (0.2, COOLING_NOTE),
    ("VP2", "condensate_pump_out", "T"): (
        0.35, "half of the difference comes from the cooling water flow (see exhaust), half from the pump: " + PUMP_NOTE
    ),
    ("VP2", "feed_pump_out", "T"): (0.45, PUMP_NOTE),
    ("VP2", "feedwater", "T"): (0.6, "0.4 K from the feed pump and 0.15 K from the steam properties, see the notes"),
    ("VP2", "preheater_out", "T"): (0.6, "follows from the lower feedwater temperature"),
    ("VP2", "hp_drain_2", "p"): (
        0.12, "steam properties: with the main steam enthalpy of the report the difference is 0.01 bar"
    ),
}

COOLING_WATER_NOTE = (
    "These values of Fig. {} do not fit together in our calculation: the condenser duty and the cooling water flow "
    "give {} degC"
)
DEVIATIONS = {
    ("VP4", "cooling_water_out", "T"): COOLING_WATER_NOTE.format(4, 37.93),
    ("VP3", "cooling_water_out", "T"): COOLING_WATER_NOTE.format(8, 36.77),
    ("VP2", "cooling_water_out", "T"): COOLING_WATER_NOTE.format(9, 34.19),
    ("VP4", "turbine", "P_shaft"): "the stage powers of Table 3 add up to 36082.5 kW",
    ("VP4", "boiler", "UA"): (
        "assumption of the model: two zones (preheating, evaporation) with one heat transfer coefficient, the report "
        "does not say how it evaluates the steam generator"
    ),
    ("VP4", "condenser", "UA"): (
        "the values of Table 3 and Fig. 4 do not fit together in our calculation: the labels of Fig. 4 give 7040 to "
        "7080 kW/K"
    ),
    ("VP4", "hp_preheater_1", "UA"): (
        "the values of Table 3 and Fig. 4 do not fit together in our calculation: the labels of Fig. 4 give 855.1 kW/K"
    ),
    ("VP4", "superheater", "UA"): (
        "the values of Table 3 and Fig. 4 do not fit together in our calculation: the labels of Fig. 4 give 287.5 kW/K"
    ),
    ("VP4", "lp_preheater_1", "UA"): (
        "the values of Table 3 and Fig. 4 do not fit together in our calculation: the labels of Fig. 4 give 462.3 kW/K"
    ),
    ("VP4", "hp_preheater_2", "UA"): (
        "steam properties: extraction 1 is 0.9 K colder than in Fig. 4, which reduces the temperature difference at "
        "the hot end from 6.8 to 5.9 K"
    ),
}

COMMON_NOTES = [
    "The values are labels of scanned figures. VP is the operating point of the report, HP and LP are high and low "
    "pressure, extractions are counted in flow direction.",
    "The code of the report (EASY) uses other steam properties than TESPy (IAPWS-95). At the main steam state the "
    "printed enthalpy is 1.9 to 2.6 kJ/kg higher than IAPWS-95, which is 0.5 to 0.7 K, at the first HP extraction 1.0 "
    "to 1.4 kJ/kg lower.",
]
DESIGN_NOTES = COMMON_NOTES + [
    "The report does not describe some parts, the model assumes: a steam generator with two zones and one heat "
    "transfer coefficient, one effective efficiency per pump that follows from the states of Fig. 4, an oil enthalpy "
    "fitted to the labels of the figures, no pressure drop of the oil and no mechanical losses.",
    "UA is the heat transfer capability, duty divided by the logarithmic mean of the temperature differences at both "
    "ends. For four heat exchangers the values of Table 3 and Fig. 4 do not fit together in our calculation.",
]
PART_LOAD_NOTES = COMMON_NOTES + [
    "Inputs at part load are the gross electric power, the main steam pressure, the inlet temperature of the oil, the "
    "cooling water and the two leakage flows. All other values follow from the design case and the part-load equations "
    "of the report.",
    "The steam generator outlet of the figure is printed with 2000.0 kJ/kg. This does not fit together with the "
    "heat balance of the oil in our calculation, which gives about 2725 kJ/kg (saturated steam).",
]
PUMP_NOTES = [
    "Each pump and its control valve are one component in the model. The report models them separately with pumps at "
    "constant speed, whose head rises at low flow. The efficiency of pump and valve together, from the labels of the "
    "figures, falls to 84 % of the design value for the feed pump, the pump equation of the report (Eq. 20) alone "
    "gives 89 %. The feedwater is therefore 0.4 K colder behind the pump.",
]


def _rounding(quantity, value):
    """Half of the last printed digit of a figure label."""
    return 0.05 if quantity in ("p", "T") and value >= 100 else 0.005


def _finish(rows):
    """Reference table with the tolerances and notes of single values."""
    ref = pd.DataFrame(rows, columns=INDEX + ["value", "source", "atol"])
    ref["unit_of_measure"] = ref["quantity"].map(UNITS)
    keys = list(zip(ref["point"], ref["item"], ref["quantity"]))
    single = [MODEL_TOLERANCES.get(key, (nan, "")) for key in keys]
    ref["model_atol"] = [tolerance for tolerance, _ in single]
    ref["note"] = [DEVIATIONS.get(key, note) for key, (_, note) in zip(keys, single)]
    return ref.set_index(INDEX)[["value", "unit_of_measure", "source", "note", "atol", "model_atol"]]


def _streams(point, results, source):
    states = STREAMS.loc[point]
    return [
        (
            "stream", point, stream, quantity, states.loc[stream, quantity], source,
            _rounding(quantity, states.loc[stream, quantity]),
        )
        for quantity, streams in results.items() for stream in streams
    ]


def design_reference():
    """Results of the design calculation at VP4: states and shaft power of
    Fig. 4, heat transfer capabilities of Table 3."""
    rows = _streams("VP4", DESIGN_RESULTS, "Fig. 4")
    rows.append(("power", "VP4", "turbine", "P_shaft", POWER.loc["VP4", "P_shaft"], "Fig. 4", nan))
    rows += [("heat_exchanger", "VP4", name, "UA", UA, "Table 3", nan) for name, UA in UA_DESIGN["UA"].items()]
    return _finish(rows)


def part_load_reference(point):
    """States of a part-load heat balance. The shaft power is not compared,
    it follows from the electric power, which is an input."""
    return _finish(_streams(point, PART_LOAD_RESULTS, {"VP3": "Fig. 8", "VP2": "Fig. 9"}[point]))

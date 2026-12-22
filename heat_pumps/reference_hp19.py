"""Published values of Jørgensen, Ommen, Markussen, Elmegaard (2019),
Mapping of Coefficient of Performance for large-scale ammonia heat pumps for
district heating systems, 25th IIR International Congress of Refrigeration,
manuscript 1276, doi:10.18462/iir.icr.2019.1276.

- Table 3: eight configurations at supply/return 80/50 degC and source
  outlet 5 degC.
- Fig. 2: best COP and its Lorenz efficiency for 12 sink temperature sets x
  30 source outlet temperatures, colour coded by the best configuration
  (blue: configuration 6, orange: configuration 8).

:py:func:`reference` returns the values of one configuration,
:py:func:`map_reference` those of Fig. 2, one row per value.
"""
from math import nan

import numpy as np
import pandas as pd

SOURCE = (
    "Jørgensen, Ommen, Markussen, Elmegaard (2019), Mapping of Coefficient "
    "of Performance for large-scale ammonia heat pumps for district heating "
    "systems, 25th IIR ICR, manuscript 1276, doi:10.18462/iir.icr.2019.1276"
)
_LORENZ_NOTE = (
    "The Lorenz efficiency is the COP divided by the Lorenz COP, which is formed with the logarithmic mean temperature "
    "of the district heating water and the outlet temperature of the heat source (not its mean temperature)."
)
NOTES = [
    "The COP uses the shaft power of the compressors, there is no motor efficiency.",
    _LORENZ_NOTE,
]
_ETA_L_NOTE = (
    "The Lorenz efficiency is {:.3f} percentage points below the printed value, slightly more than the rounding of the "
    "print. The cause is unknown."
)
_HP_DIS_NOTE = (
    "The high-stage discharge temperature of unit {} is {} K above the printed value, slightly more than the rounding "
    "of the print. The cause is unknown."
)
CASE_NOTES = {
    2: [_ETA_L_NOTE.format(0.056), _HP_DIS_NOTE.format(1, 0.054)],
    5: [_HP_DIS_NOTE.format(2, 0.058)],
    6: [_ETA_L_NOTE.format(0.057), _HP_DIS_NOTE.format(2, 0.051)],
    7: [_HP_DIS_NOTE.format(2, 0.058)],
    8: [_HP_DIS_NOTE.format(2, 0.051)],
}
MAP_NOTES = [
    "Fig. 2 prints the COP to one decimal and the Lorenz efficiency to 1 %.",
    _LORENZ_NOTE,
    "Every cell is solved with the configuration its colour in Fig. 2 marks as the best, configuration 6 (blue) or "
    "configuration 8 (orange). The text of the paper names configuration 7, which might be a misprint for 8.",
    "A few cells deviate slightly more than the rounding of the figure, by up to 0.053 in the COP and by up to 0.52 "
    "percentage points in the Lorenz efficiency. The model is below the figure in all of them. The cause is unknown.",
]

# unit types per configuration from the sink inlet
CONFIGS = {
    1: ("A",), 2: ("B0",), 3: ("B",), 4: ("A", "A"), 5: ("B0", "B0"),
    6: ("B", "B"), 7: ("A", "B0"), 8: ("A", "B"),
}

# Table 3: COP and Lorenz efficiency in %
TABLE3 = pd.DataFrame([
    (1, 3.16, 55.9), (2, 3.20, 56.6), (3, 3.129, 58.2), (4, 3.18, 56.2),
    (5, 3.31, 58.5), (6, 3.38, 59.9), (7, 3.26, 57.7), (8, 3.30, 58.4),
], columns=["config", "COP", "eta_L"]).set_index("config")

# Table 3: discharge temperature per compressor in degC
DISCHARGE = pd.DataFrame([
    (1, 1, "dis", 193.6),
    (2, 1, "lp_dis", 94.1), (2, 1, "hp_dis", 131.0),
    (3, 1, "lp_dis", 94.5), (3, 1, "hp_dis", 131.5),
    (4, 1, "dis", 167.5), (4, 2, "dis", 202.7),
    (5, 1, "lp_dis", 81.0), (5, 1, "hp_dis", 111.8), (5, 2, "lp_dis", 96.5), (5, 2, "hp_dis", 134.5),
    (6, 1, "lp_dis", 81.2), (6, 1, "hp_dis", 111.9), (6, 2, "lp_dis", 96.6), (6, 2, "hp_dis", 134.7),
    (7, 1, "dis", 167.5), (7, 2, "lp_dis", 96.5), (7, 2, "hp_dis", 134.5),
    (8, 1, "dis", 167.5), (8, 2, "lp_dis", 96.6), (8, 2, "hp_dis", 134.7),
], columns=["config", "unit", "state", "T"]).set_index(["config", "unit", "state"])

COP_CONFIG3_NOTE = (
    "This might be a misprint: Table 3 also states that this COP is 2.7 % below the maximum of 3.38, and its Lorenz "
    "efficiency is 58.2 %. Both give a COP of 3.29."
)

# half of the last printed digit
TOLERANCES = pd.DataFrame([
    ("COP", 0.005, 0.0, ""), ("eta_L", 0.05, 0.0, ""),
    ("T", 0.05, 0.0,
     "The paper uses EES with the ammonia equation of state of Tillner-Roth et al. (1993), CoolProp the one of "
     "Gao et al. (2023). With the older equation the discharge temperatures of the model rise by up to 0.34 K."),
], columns=["quantity", "atol", "rtol", "reason"]).set_index("quantity")
# effect of the equation of state on the discharge temperatures in K. The
# high stages (config, unit) below are 0.05 to 0.06 K above the print, which
# the older equation does not explain
DISCHARGE_MODEL_ATOL = 0.35
UNEXPLAINED_HP_DIS = [(2, 1), (5, 2), (6, 2), (7, 2), (8, 2)]

UNITS = {"COP": "-", "eta_L": "%", "T": "degC"}

FIG2 = pd.DataFrame([
    # supply 70 degC, return 35, 40, 45, 50 degC per line
    (70, 35, 1, 3.7, 58), (70, 40, 1, 3.6, 59), (70, 45, 1, 3.5, 60), (70, 50, 1, 3.4, 61),
    (70, 35, 2, 3.8, 58), (70, 40, 2, 3.7, 59), (70, 45, 2, 3.6, 60), (70, 50, 2, 3.5, 61),
    (70, 35, 3, 3.8, 58), (70, 40, 3, 3.7, 59), (70, 45, 3, 3.6, 60), (70, 50, 3, 3.5, 60),
    (70, 35, 4, 3.9, 58), (70, 40, 4, 3.8, 59), (70, 45, 4, 3.7, 60), (70, 50, 4, 3.6, 60),
    (70, 35, 5, 4.0, 58), (70, 40, 5, 3.9, 59), (70, 45, 5, 3.8, 59), (70, 50, 5, 3.6, 60),
    (70, 35, 6, 4.0, 57), (70, 40, 6, 3.9, 58), (70, 45, 6, 3.8, 59), (70, 50, 6, 3.7, 60),
    (70, 35, 7, 4.1, 57), (70, 40, 7, 4.0, 58), (70, 45, 7, 3.9, 59), (70, 50, 7, 3.8, 60),
    (70, 35, 8, 4.2, 57), (70, 40, 8, 4.1, 58), (70, 45, 8, 3.9, 59), (70, 50, 8, 3.8, 60),
    (70, 35, 9, 4.3, 56), (70, 40, 9, 4.1, 58), (70, 45, 9, 4.0, 59), (70, 50, 9, 3.9, 59),
    (70, 35, 10, 4.3, 56), (70, 40, 10, 4.2, 57), (70, 45, 10, 4.1, 58), (70, 50, 10, 4.0, 59),
    (70, 35, 11, 4.4, 56), (70, 40, 11, 4.3, 57), (70, 45, 11, 4.2, 58), (70, 50, 11, 4.0, 59),
    (70, 35, 12, 4.5, 56), (70, 40, 12, 4.4, 57), (70, 45, 12, 4.2, 58), (70, 50, 12, 4.1, 59),
    (70, 35, 13, 4.6, 55), (70, 40, 13, 4.4, 57), (70, 45, 13, 4.3, 58), (70, 50, 13, 4.2, 59),
    (70, 35, 14, 4.7, 55), (70, 40, 14, 4.5, 56), (70, 45, 14, 4.4, 57), (70, 50, 14, 4.2, 59),
    (70, 35, 15, 4.8, 55), (70, 40, 15, 4.6, 56), (70, 45, 15, 4.5, 57), (70, 50, 15, 4.3, 58),
    (70, 35, 16, 4.9, 54), (70, 40, 16, 4.7, 56), (70, 45, 16, 4.6, 57), (70, 50, 16, 4.4, 58),
    (70, 35, 17, 5.0, 54), (70, 40, 17, 4.8, 55), (70, 45, 17, 4.6, 57), (70, 50, 17, 4.5, 58),
    (70, 35, 18, 5.1, 53), (70, 40, 18, 4.9, 55), (70, 45, 18, 4.7, 56), (70, 50, 18, 4.6, 58),
    (70, 35, 19, 5.2, 53), (70, 40, 19, 5.0, 55), (70, 45, 19, 4.8, 56), (70, 50, 19, 4.7, 57),
    (70, 35, 20, 5.3, 52), (70, 40, 20, 5.1, 54), (70, 45, 20, 4.9, 56), (70, 50, 20, 4.8, 57),
    (70, 35, 21, 5.4, 52), (70, 40, 21, 5.2, 54), (70, 45, 21, 5.0, 55), (70, 50, 21, 4.9, 57),
    (70, 35, 22, 5.6, 52), (70, 40, 22, 5.3, 53), (70, 45, 22, 5.2, 55), (70, 50, 22, 5.0, 57),
    (70, 35, 23, 5.7, 51), (70, 40, 23, 5.5, 53), (70, 45, 23, 5.3, 55), (70, 50, 23, 5.1, 56),
    (70, 35, 24, 5.8, 50), (70, 40, 24, 5.6, 53), (70, 45, 24, 5.4, 54), (70, 50, 24, 5.2, 56),
    (70, 35, 25, 6.0, 50), (70, 40, 25, 5.7, 52), (70, 45, 25, 5.5, 54), (70, 50, 25, 5.3, 56),
    (70, 35, 26, 6.1, 49), (70, 40, 26, 5.9, 52), (70, 45, 26, 5.6, 54), (70, 50, 26, 5.4, 55),
    (70, 35, 27, 6.3, 49), (70, 40, 27, 6.0, 51), (70, 45, 27, 5.8, 53), (70, 50, 27, 5.6, 55),
    (70, 35, 28, 6.5, 48), (70, 40, 28, 6.2, 50), (70, 45, 28, 5.9, 53), (70, 50, 28, 5.7, 54),
    (70, 35, 29, 6.7, 47), (70, 40, 29, 6.3, 50), (70, 45, 29, 6.1, 52), (70, 50, 29, 5.8, 54),
    (70, 35, 30, 6.8, 47), (70, 40, 30, 6.5, 49), (70, 45, 30, 6.2, 52), (70, 50, 30, 6.0, 54),
    # supply 75 degC, return 35, 40, 45, 50 degC per line
    (75, 35, 1, 3.6, 58), (75, 40, 1, 3.5, 59), (75, 45, 1, 3.4, 60), (75, 50, 1, 3.3, 61),
    (75, 35, 2, 3.6, 58), (75, 40, 2, 3.5, 59), (75, 45, 2, 3.4, 60), (75, 50, 2, 3.4, 60),
    (75, 35, 3, 3.7, 58), (75, 40, 3, 3.6, 59), (75, 45, 3, 3.5, 60), (75, 50, 3, 3.4, 60),
    (75, 35, 4, 3.7, 58), (75, 40, 4, 3.6, 59), (75, 45, 4, 3.6, 59), (75, 50, 4, 3.5, 60),
    (75, 35, 5, 3.8, 58), (75, 40, 5, 3.7, 59), (75, 45, 5, 3.6, 59), (75, 50, 5, 3.5, 60),
    (75, 35, 6, 3.9, 57), (75, 40, 6, 3.8, 58), (75, 45, 6, 3.7, 59), (75, 50, 6, 3.6, 60),
    (75, 35, 7, 3.9, 57), (75, 40, 7, 3.8, 58), (75, 45, 7, 3.7, 59), (75, 50, 7, 3.6, 60),
    (75, 35, 8, 4.0, 57), (75, 40, 8, 3.9, 58), (75, 45, 8, 3.8, 59), (75, 50, 8, 3.7, 59),
    (75, 35, 9, 4.1, 57), (75, 40, 9, 3.9, 58), (75, 45, 9, 3.8, 59), (75, 50, 9, 3.7, 59),
    (75, 35, 10, 4.1, 56), (75, 40, 10, 4.0, 57), (75, 45, 10, 3.9, 58), (75, 50, 10, 3.8, 59),
    (75, 35, 11, 4.2, 56), (75, 40, 11, 4.1, 57), (75, 45, 11, 4.0, 58), (75, 50, 11, 3.9, 59),
    (75, 35, 12, 4.3, 56), (75, 40, 12, 4.2, 57), (75, 45, 12, 4.0, 58), (75, 50, 12, 3.9, 59),
    (75, 35, 13, 4.4, 55), (75, 40, 13, 4.2, 57), (75, 45, 13, 4.1, 58), (75, 50, 13, 4.0, 59),
    (75, 35, 14, 4.4, 55), (75, 40, 14, 4.3, 56), (75, 45, 14, 4.2, 57), (75, 50, 14, 4.1, 58),
    (75, 35, 15, 4.5, 55), (75, 40, 15, 4.4, 56), (75, 45, 15, 4.3, 57), (75, 50, 15, 4.1, 58),
    (75, 35, 16, 4.6, 54), (75, 40, 16, 4.5, 56), (75, 45, 16, 4.3, 57), (75, 50, 16, 4.2, 58),
    (75, 35, 17, 4.7, 54), (75, 40, 17, 4.6, 55), (75, 45, 17, 4.4, 57), (75, 50, 17, 4.3, 58),
    (75, 35, 18, 4.8, 54), (75, 40, 18, 4.6, 55), (75, 45, 18, 4.5, 56), (75, 50, 18, 4.3, 57),
    (75, 35, 19, 4.9, 53), (75, 40, 19, 4.7, 55), (75, 45, 19, 4.6, 56), (75, 50, 19, 4.4, 57),
    (75, 35, 20, 5.0, 53), (75, 40, 20, 4.8, 54), (75, 45, 20, 4.7, 56), (75, 50, 20, 4.5, 57),
    (75, 35, 21, 5.1, 52), (75, 40, 21, 4.9, 54), (75, 45, 21, 4.8, 55), (75, 50, 21, 4.6, 57),
    (75, 35, 22, 5.2, 52), (75, 40, 22, 5.0, 54), (75, 45, 22, 4.9, 55), (75, 50, 22, 4.7, 56),
    (75, 35, 23, 5.3, 51), (75, 40, 23, 5.1, 53), (75, 45, 23, 5.0, 55), (75, 50, 23, 4.8, 56),
    (75, 35, 24, 5.4, 51), (75, 40, 24, 5.2, 53), (75, 45, 24, 5.1, 54), (75, 50, 24, 4.9, 56),
    (75, 35, 25, 5.6, 50), (75, 40, 25, 5.4, 52), (75, 45, 25, 5.2, 54), (75, 50, 25, 5.0, 55),
    (75, 35, 26, 5.7, 50), (75, 40, 26, 5.5, 52), (75, 45, 26, 5.3, 54), (75, 50, 26, 5.1, 55),
    (75, 35, 27, 5.9, 49), (75, 40, 27, 5.6, 51), (75, 45, 27, 5.4, 53), (75, 50, 27, 5.2, 55),
    (75, 35, 28, 6.0, 49), (75, 40, 28, 5.7, 51), (75, 45, 28, 5.5, 53), (75, 50, 28, 5.3, 54),
    (75, 35, 29, 6.2, 48), (75, 40, 29, 5.9, 50), (75, 45, 29, 5.6, 52), (75, 50, 29, 5.4, 54),
    (75, 35, 30, 6.3, 47), (75, 40, 30, 6.0, 50), (75, 45, 30, 5.8, 52), (75, 50, 30, 5.5, 53),
    # supply 80 degC, return 35, 40, 45, 50 degC per line
    (80, 35, 1, 3.4, 58), (80, 40, 1, 3.4, 59), (80, 45, 1, 3.3, 60), (80, 50, 1, 3.2, 60),
    (80, 35, 2, 3.5, 58), (80, 40, 2, 3.4, 59), (80, 45, 2, 3.3, 60), (80, 50, 2, 3.2, 60),
    (80, 35, 3, 3.6, 58), (80, 40, 3, 3.5, 59), (80, 45, 3, 3.4, 60), (80, 50, 3, 3.3, 60),
    (80, 35, 4, 3.6, 58), (80, 40, 4, 3.5, 59), (80, 45, 4, 3.4, 59), (80, 50, 4, 3.3, 60),
    (80, 35, 5, 3.7, 58), (80, 40, 5, 3.6, 58), (80, 45, 5, 3.5, 59), (80, 50, 5, 3.4, 60),
    (80, 35, 6, 3.7, 57), (80, 40, 6, 3.6, 58), (80, 45, 6, 3.5, 59), (80, 50, 6, 3.4, 60),
    (80, 35, 7, 3.8, 57), (80, 40, 7, 3.7, 58), (80, 45, 7, 3.6, 59), (80, 50, 7, 3.5, 60),
    (80, 35, 8, 3.8, 57), (80, 40, 8, 3.7, 58), (80, 45, 8, 3.6, 59), (80, 50, 8, 3.5, 59),
    (80, 35, 9, 3.9, 57), (80, 40, 9, 3.8, 58), (80, 45, 9, 3.7, 58), (80, 50, 9, 3.6, 59),
    (80, 35, 10, 4.0, 56), (80, 40, 10, 3.8, 57), (80, 45, 10, 3.7, 58), (80, 50, 10, 3.6, 59),
    (80, 35, 11, 4.0, 56), (80, 40, 11, 3.9, 57), (80, 45, 11, 3.8, 58), (80, 50, 11, 3.7, 59),
    (80, 35, 12, 4.1, 56), (80, 40, 12, 4.0, 57), (80, 45, 12, 3.9, 58), (80, 50, 12, 3.8, 59),
    (80, 35, 13, 4.2, 55), (80, 40, 13, 4.0, 57), (80, 45, 13, 3.9, 58), (80, 50, 13, 3.8, 58),
    (80, 35, 14, 4.2, 55), (80, 40, 14, 4.1, 56), (80, 45, 14, 4.0, 57), (80, 50, 14, 3.9, 58),
    (80, 35, 15, 4.3, 55), (80, 40, 15, 4.2, 56), (80, 45, 15, 4.1, 57), (80, 50, 15, 3.9, 58),
    (80, 35, 16, 4.4, 54), (80, 40, 16, 4.3, 56), (80, 45, 16, 4.1, 57), (80, 50, 16, 4.0, 58),
    (80, 35, 17, 4.5, 54), (80, 40, 17, 4.3, 55), (80, 45, 17, 4.2, 57), (80, 50, 17, 4.1, 58),
    (80, 35, 18, 4.6, 54), (80, 40, 18, 4.4, 55), (80, 45, 18, 4.3, 56), (80, 50, 18, 4.1, 57),
    (80, 35, 19, 4.6, 53), (80, 40, 19, 4.5, 55), (80, 45, 19, 4.4, 56), (80, 50, 19, 4.2, 57),
    (80, 35, 20, 4.7, 53), (80, 40, 20, 4.6, 54), (80, 45, 20, 4.4, 56), (80, 50, 20, 4.3, 57),
    (80, 35, 21, 4.8, 53), (80, 40, 21, 4.7, 54), (80, 45, 21, 4.5, 55), (80, 50, 21, 4.4, 57),
    (80, 35, 22, 4.9, 52), (80, 40, 22, 4.8, 54), (80, 45, 22, 4.6, 55), (80, 50, 22, 4.4, 56),
    (80, 35, 23, 5.0, 52), (80, 40, 23, 4.8, 53), (80, 45, 23, 4.7, 55), (80, 50, 23, 4.5, 56),
    (80, 35, 24, 5.1, 51), (80, 40, 24, 4.9, 53), (80, 45, 24, 4.8, 54), (80, 50, 24, 4.6, 56),
    (80, 35, 25, 5.2, 51), (80, 40, 25, 5.0, 52), (80, 45, 25, 4.9, 54), (80, 50, 25, 4.7, 55),
    (80, 35, 26, 5.4, 50), (80, 40, 26, 5.1, 52), (80, 45, 26, 5.0, 54), (80, 50, 26, 4.8, 55),
    (80, 35, 27, 5.5, 50), (80, 40, 27, 5.3, 52), (80, 45, 27, 5.1, 53), (80, 50, 27, 4.9, 55),
    (80, 35, 28, 5.6, 49), (80, 40, 28, 5.4, 51), (80, 45, 28, 5.2, 53), (80, 50, 28, 5.0, 54),
    (80, 35, 29, 5.7, 49), (80, 40, 29, 5.5, 51), (80, 45, 29, 5.3, 52), (80, 50, 29, 5.1, 54),
    (80, 35, 30, 5.9, 48), (80, 40, 30, 5.6, 50), (80, 45, 30, 5.4, 52), (80, 50, 30, 5.2, 53),
], columns=["supply", "return", "source_out", "COP", "eta_L"])

# orange cells of Fig. 2 (configuration 8 best): from this source outlet
# temperature up to 30 degC, all other cells are blue (configuration 6)
FIG2_CONFIG8 = pd.DataFrame([
    (70, 35, 25), (75, 35, 23), (75, 40, 29), (80, 35, 22), (80, 40, 28),
], columns=["supply", "return", "first_source_out"])

MAP_TOLERANCES = pd.DataFrame([
    ("COP", 0.05, 0.0), ("eta_L", 0.5, 0.0),
], columns=["quantity", "atol", "rtol"]).set_index("quantity")

MAP_INDEX = ["table", "supply", "return", "source_out", "quantity"]


def reference(config):
    """Published values of one configuration, index (table, unit, item,
    quantity), columns value, unit_of_measure, source, note,
    model_atol."""
    kpi = TABLE3.loc[[config]].rename_axis("unit").rename(index={config: 0})
    kpi = kpi.melt(ignore_index=False, var_name="quantity").reset_index()
    kpi["table"] = "kpi"
    kpi["item"] = "plant"
    discharge = DISCHARGE.loc[config].reset_index().rename(columns={"state": "item", "T": "value"})
    discharge["table"] = "discharge"
    discharge["quantity"] = "T"
    ref = pd.concat([kpi, discharge]).set_index(["table", "unit", "item", "quantity"]).sort_index()
    ref["unit_of_measure"] = ref.index.get_level_values("quantity").map(UNITS)
    ref["source"] = "Table 3"
    ref["note"] = ""
    ref["model_atol"] = nan
    ref.loc["discharge", "model_atol"] = DISCHARGE_MODEL_ATOL
    for n, unit in UNEXPLAINED_HP_DIS:
        if n == config:
            ref.loc[("discharge", unit, "hp_dis", "T"), "model_atol"] = nan
    if config == 3:
        ref.loc[("kpi", 0, "plant", "COP"), "note"] = COP_CONFIG3_NOTE
    return ref[["value", "unit_of_measure", "source", "note", "model_atol"]]


def best_configuration(cells):
    """Colour of the cells of Fig. 2 as configuration number."""
    first = cells.merge(FIG2_CONFIG8, on=["supply", "return"], how="left")["first_source_out"]
    return np.where(cells["source_out"].to_numpy() >= first.fillna(np.inf).to_numpy(), 8, 6)


def map_reference():
    """Fig. 2, index (table, supply, return, source_out, quantity)."""
    cells = FIG2.copy()
    ref = cells.melt(id_vars=["supply", "return", "source_out"], var_name="quantity")
    ref["table"] = "map"
    ref = ref.set_index(MAP_INDEX).sort_index()
    ref["unit_of_measure"] = ref.index.get_level_values("quantity").map(UNITS)
    ref["source"] = "Fig. 2"
    ref["note"] = ""
    return ref[["value", "unit_of_measure", "source", "note"]]

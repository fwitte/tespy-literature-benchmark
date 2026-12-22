"""Published model results of Dawo, Wieland, Spliethoff (2019), Kalina power
plant part load modeling, Energy 174, 625-637.

The paper prints the results of its four part-load models per operating
point in Fig. 8 (gross power and working fluid mass flow). These are the
reference. The measured operating data of Table 6 are inputs of the models
(brine conditions, design values).

:py:func:`variant_reference` returns one row per value with the index
(table, point, item, quantity): table "power" with the turbine and "state"
with the stream as item.
"""
from math import nan

import pandas as pd

SOURCE = (
    "Dawo, Wieland, Spliethoff (2019), Kalina power plant part load "
    "modeling, Energy 174, 625-637, doi:10.1016/j.energy.2019.02.173"
)
POINTS = ("MP", "P1", "P2", "P3", "P4")
INDEX = ["table", "point", "item", "quantity"]

# Table 6, measured operating data: T in degC, p in bar, m in kg/s
STATES = pd.DataFrame([
    ("MP", "1", 27, 20.35, 29.21), ("MP", "2", 58, 20.04, nan), ("MP", "3", 120, 18.96, nan), ("MP", "4", 119, 18.7, 28.42),
    ("MP", "5", nan, 8.82, nan), ("MP", "6", 120, 18.88, nan), ("MP", "8", 94, 8.65, nan),
    ("MP", "9", 48, 8.42, nan), ("MP", "10", 24.4, 8.36, nan), ("MP", "A", 124, 9.11, 122),
    ("P1", "1", 22, 19.76, 20.29), ("P1", "2", 58, 19.36, nan), ("P1", "3", 120, 18.28, nan), ("P1", "4", 120, 18.15, 19.2),
    ("P1", "5", nan, 7.29, nan), ("P1", "6", 120, 18.2, nan), ("P1", "8", 90, 7.03, nan),
    ("P1", "9", 47, 6.87, nan), ("P1", "10", 18.87, 6.86, nan), ("P1", "A", 124, 8.51, 80),
    ("P2", "1", 19, 19.77, 20.42), ("P2", "2", 57, 19.38, nan), ("P2", "3", 120, 18.25, nan), ("P2", "4", 120, 18.11, 19.49),
    ("P2", "5", nan, 6.71, nan), ("P2", "6", 120, 18.16, nan), ("P2", "8", 88, 6.45, nan),
    ("P2", "9", 45, 6.24, nan), ("P2", "10", 16.47, 6.19, nan), ("P2", "A", 124, 8.98, 84),
    ("P3", "1", 15, 19.65, 20.42), ("P3", "2", 57, 19.42, nan), ("P3", "3", 121, 18.85, nan), ("P3", "4", 121, 18.73, 19.78),
    ("P3", "5", nan, 6.42, nan), ("P3", "6", 121, 18.8, nan), ("P3", "8", 87, 6.29, nan),
    ("P3", "9", 42, 6.14, nan), ("P3", "10", 12.93, 6.13, nan), ("P3", "A", 124, 8.69, 91),
    ("P4", "1", 13, 19.36, 14.36), ("P4", "2", 56, 19.15, nan), ("P4", "3", 120, 18.87, nan), ("P4", "4", 120, 18.81, 13.98),
    ("P4", "5", nan, 6.01, nan), ("P4", "6", 120, 18.83, nan), ("P4", "8", 84, 5.89, nan),
    ("P4", "9", 40, 5.82, nan), ("P4", "10", 11.6, 5.81, nan), ("P4", "A", 124, 8.32, 64),
], columns=["point", "state", "T", "p", "m"]).set_index(["point", "state"])

# Fig. 8 (raster, 300 dpi), marker centres read with
# paper_sources/digitize_fig8.py at the x of the measured points: gross power
# in kW at all points, working fluid mass flow in kg/s at MP and P4 (the
# markers of P1 to P3 lie at the same measured mass flow and overlap). The
# mass flow at MP is the design input 29.2 kg/s of the models except Model-5.
FIG8_POWER = pd.DataFrame([
    ("design_point", 2353, 1733, 1808, 1904, 1474),
    ("literature", 2428, 772, 910, 1098, 422),
    ("model4", 2370, 1278, 1407, 1564, 910),
    ("model5", 2319, 1486, 1645, 1969, 1098),
], columns=["variant"] + list(POINTS)).set_index("variant")
FIG8_MASS_FLOW = pd.DataFrame([
    ("design_point", 29.84, 18.72),
    ("literature", 29.93, 19.44),
    ("model4", 30.38, 15.38),
    ("model5", 30.43, 13.82),
], columns=["variant", "MP", "P4"]).set_index("variant")

# reading accuracy of Fig. 8 (2 pixels): 10 kW and 0.1 kg/s
REASONS = {
    "design_point": (
        "The paper's model circulates 29.84 kg/s at the maximum operating point, 2.2 % more than the 29.2 kg/s of its "
        "Table 2, which are set here. The power per kg of working fluid agrees within 0.3 % there."
    ),
    "literature": (
        "The paper's model circulates 29.93 kg/s at the maximum operating point, 2.5 % more than the 29.2 kg/s of its "
        "Table 2, which are set here."
    ),
    "model4": (
        "The paper's model circulates 30.38 kg/s at the maximum operating point, 4 % more than the 29.2 kg/s of its "
        "Table 2, which are set here. The power per kg of working fluid agrees within 0.3 % there."
    ),
    "model5": (
        "The paper does not state which pressure represents a 1 bar condensation pressure level, the midpoint is used "
        "here. 0.5 bar more or less change the power by 3 to 6 %."
    ),
}

NOTES = [
    "The reference values are read from the raster image of Fig. 8 to about 10 kW and 0.1 kg/s. The markers of the "
    "maximum operating point MP overlap and are read from their visible part.",
    "The mass flows of points P1 to P3 overlap in Fig. 8 and cannot be assigned to a point. They are not compared.",
    "The paper uses Aspen Plus with a property method it does not state. TESPy uses the IAPWS G4-01 formulation for "
    "ammonia-water mixtures.",
    "The heat transfer coefficient times area (UA) of the recuperator follows from the measured temperature T9. The "
    "measured temperatures of its two sides give different heat flows (12.4 and 16.7 MW), so only one side can be met.",
]
VARIANT_NOTES = {
    "design_point": (
        "Design point model: the turbine efficiency, the turbine outlet pressure and the UA of both heat exchangers "
        "keep their design values in part load."
    ),
    "literature": (
        "Literature model: turbine efficiency after Eq. 4, cone law after Eq. 7 and UA proportional to the mass flow "
        "to the power of 0.8. The power at P1 to P4 is 5 to 9 % below the paper. The cause is unknown: with the "
        "higher mass flow of the paper as design input, it is still 5 to 9 % below."
    ),
    "model4": (
        "Model-4: turbine efficiency polynomial of Eq. 1, constant turbine outlet pressure and UA over the mass flow "
        "with the fitted exponents. Eq. 1 gives 0.991 times the design efficiency at the design point, so the power "
        "at MP is 0.9 % below the one of the design."
    ),
    "model5": (
        "Model-5: as Model-4, but the condensation pressure is set to discrete levels of 1 bar. The midpoint of the "
        "level is used, because the paper does not state its pressure."
    ),
}

LITERATURE_MP_NOTE = (
    "The paper's literature model gives 2428 kW at the maximum operating point, 3.2 % more than its design point model "
    "(2353 kW), although its efficiency law (Eq. 4) and cone law (Eq. 7) return the design values there. Another 2.5 % "
    "come from its higher mass flow."
)
MODEL5_MP_NOTE = (
    "The paper's model gives 4.2 % more than the 29.2 kg/s of its Table 2. In TESPy the condensation pressure level of "
    "8 bar, lower than the 8.42 bar of the design, reduces the mass flow by 1.4 %."
)
DEVIATIONS = {
    ("literature", "power", "MP"): LITERATURE_MP_NOTE,
    ("model5", "state", "MP"): MODEL5_MP_NOTE,
}

# size of the model difference stated in REASONS
MODEL_TOLERANCES = {"design_point": 0.022, "literature": 0.025, "model4": 0.04, "model5": 0.04}


def tolerances(variant):
    """Reading accuracy of Fig. 8 and model tolerance of one variant, which
    includes the reading accuracy."""
    return pd.DataFrame([
        ("P", 10.0, 0.0, 10.0, MODEL_TOLERANCES[variant], REASONS[variant]),
        ("m", 0.1, 0.0, 0.1, MODEL_TOLERANCES[variant], REASONS[variant]),
    ], columns=["quantity", "atol", "rtol", "model_atol", "model_rtol", "reason"]).set_index("quantity")


def pressure_level(p):
    """Midpoint of the 1 bar condensation pressure level of Section 4.2."""
    if p < 5.5:
        return 5.0
    if p > 9.5:
        return 10.0
    return int(p - 0.5) + 1.0


def variant_reference(variant):
    """Results of one part-load model of the paper in Fig. 8."""
    rows = [
        ("power", point, "turbine", "P", power, "kW", "Fig. 8 left")
        for point, power in FIG8_POWER.loc[variant].items()
    ]
    rows += [
        ("state", point, "1", "m", mass_flow, "kg/s", "Fig. 8 right")
        for point, mass_flow in FIG8_MASS_FLOW.loc[variant].items()
        if point != "MP" or variant == "model5"
    ]
    ref = pd.DataFrame(rows, columns=INDEX + ["value", "unit_of_measure", "source"])
    ref["note"] = [DEVIATIONS.get((variant, table, point), "") for table, point in zip(ref["table"], ref["point"])]
    return ref.set_index(INDEX).sort_index()

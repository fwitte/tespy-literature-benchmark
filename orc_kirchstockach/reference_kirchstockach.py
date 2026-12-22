"""Reference of the Kirchstockach benchmark: Heberle, Jahrfeld and
Brüggemann (2015), simulation with RefProp (Table 3) and the variation of
the LHT mass flow (Fig. 6)."""
from math import nan

import pandas as pd

SOURCE = (
    "F. Heberle, T. Jahrfeld, D. Brüggemann (2015), Thermodynamic Analysis of "
    "Double-Stage Organic Rankine Cycles for Low-Enthalpy Sources Based on a "
    "Case Study for 5.5 MWe Power Plant Kirchstockach (Germany), Proceedings "
    "World Geothermal Congress 2015, Melbourne"
)
INDEX = ["table", "item", "quantity"]

# Table 3, column 'Simulation RefProp', without the set variables and the
# values used as inputs here (pump inlet and turbine outlet temperatures)
STATES = {
    "2": {"T": 24.22}, "3": {"T": 59.47}, "4": {"T": 103.08}, "5": {"T": 104.15},
    "8": {"T": 23.71}, "9": {"T": 67.22}, "10": {"T": 69.22},
    "1": {"m": 111.01}, "7": {"m": 70.72},
    "B": {"T": 106.94}, "F": {"T": 51.84}, "H": {"T": 51.87},
}
PERFORMANCE = {
    "P_pump_HT": (225.96, "kW"), "P_pump_LT": (59.76, "kW"),
}
UNITS = {"T": "degC", "m": "kg/s", "T_C": "degC", "T_F": "degC", "m_LT": "kg/s"}

# Fig. 6: temperatures in degC and mass flow in kg/s over the mass flow of the LHT preheater in kg/s, digitized in the
# notebook of the KCORC summer school
FIG6 = pd.DataFrame({
    "m_LHT": [30, 35, 40, 45, 50, 55, 60, 65, 70, 75, 78, 80, 85, 90],
    "T_C": [87.32, 88.05, 88.83, 89.65, 90.47, 91.25, 92.07, 92.89, 93.63, 94.41, 94.82, 95.19, 95.10, 95.10],
    "T_F": [62.46, 61.64, 60.70, 59.59, 58.32, 56.89, 55.25, 53.28, 50.98, 48.20, 46.27, 44.75, 41.31, 36.80],
    "m_LT": [52.09, 54.30, 56.72, 59.35, 61.80, 64.30, 66.76, 69.26, 71.56, 74.06, 75.29, 76.35, 76.35, 76.35],
}).set_index("m_LHT")

# Table 3: half the last printed digit. The model tolerances cover the equation of state, their size was determined with
# the older one of Lemmon and Span (2006).
EOS_REASON = (
    "TESPy uses the equation of state of R245fa by Akasaka et al. (2015), RefProp contained the one of Lemmon and Span "
    "(2006) when the paper was written. With the older one this value {effect}."
)
DESIGN_TOLERANCES = pd.DataFrame([
    ("T", 0.005, 0.04, 0.0, EOS_REASON.format(effect="agrees within 0.01 K")),
    ("m", 0.005, 0.0, 0.008, EOS_REASON.format(effect="agrees within 0.05 %")),
    ("P_pump_HT", 0.005, 0.0, 0.0, ""), ("P_pump_LT", 0.005, 0.0, 0.0, ""),
], columns=["quantity", "atol", "model_atol", "model_rtol", "reason"]).set_index("quantity")
PRESSURE_LOSS_REASON = (
    "The paper does not print how the pressure loss of the high temperature module is distributed. Equal parts on its "
    "three heat exchangers are assumed here. Another distribution changes this temperature by {range}."
)
# larger model tolerance in K and its reason by state point
DESIGN_ROW_TOLERANCES = {
    "3": (0.3, EOS_REASON.format(effect="agrees within 0.03 K")),
    "F": (0.3, EOS_REASON.format(effect="agrees within 0.01 K")),
    "4": (0.6, PRESSURE_LOSS_REASON.format(range="-1.0 to 3.5 K")),
    "B": (0.2, PRESSURE_LOSS_REASON.format(range="-0.4 to 1.1 K")),
}
# notes on deviations with their cause by item
DEVIATIONS = {
    "P_pump_HT": (
        "The text gives a pump efficiency of 52 %, which is used here. The printed power corresponds to 50 % at the "
        "printed pressures and mass flow."
    ),
    "P_pump_LT": (
        "The text gives a pump efficiency of 50 %, which is used here. The printed power corresponds to 46 % at the "
        "printed pressures and mass flow."
    ),
    "H": (
        "State H is the mixture of F and G. The printed 51.87 degC is above both of them (51.84 and 51.66 degC), the "
        "balance with the printed values gives 51.74 degC."
    ),
}

# Fig. 6: reading accuracy of the digitized curves 0.3 K and 0.3 kg/s
STANMIX_REASON = (
    "Fig. 6 was calculated with the property library StanMix, TESPy uses the equation of state of Akasaka et al. "
    "(2015). The liquid heat capacity of R245fa is 2.7 % lower in StanMix according to the paper."
)
FIG6_TOLERANCES = pd.DataFrame([
    ("T_C", 0.3, 0.4, 0.0, (
        "The curve is 0.4 K above the 92.95 degC of Table 3 at the design mass flow. The model starts from Table 3."
    )),
    ("T_F", 0.3, 0.6, 0.0, STANMIX_REASON),
    ("m_LT", 0.3, 0.0, 0.015, STANMIX_REASON),
], columns=["quantity", "atol", "model_atol", "model_rtol", "reason"]).set_index("quantity")

MODULES_NOTE = (
    "LHT and HHT preheater are the low and the high temperature preheater of the high temperature (HT) module. LT is "
    "the low temperature module."
)
TURBINE_NOTE = (
    "The paper does not print the turbine efficiencies of its simulation with RefProp. The printed outlet temperatures "
    "of both turbines are inputs instead."
)
DESIGN_NOTES = [
    MODULES_NOTE,
    TURBINE_NOTE,
    "The gross power is not compared, because the paper does not print the efficiency of the generators. The turbine "
    "shaft power of the model is 5507 kW, the printed gross power is 5289 kW.",
    "The second law efficiencies are not compared. In our calculation, the equations of the paper with its ambient "
    "temperature of 8.67 degC do not give the printed values.",
]
FIG6_NOTES = [
    MODULES_NOTE,
    TURBINE_NOTE,
    "The curves of Fig. 6 are digitized, the values are read to about 0.3 K and 0.3 kg/s.",
    "The preheater outlet temperature of the geothermal water (G) is constant until the temperature difference of the "
    "LHT preheater falls to 3 K. This happens at 83 kg/s in the model and at about 80 kg/s in the paper, where the "
    "curves bend.",
]


def reference_design():
    """Values of Table 3 that are no inputs of the model."""
    rows = [
        ("states", name, quantity, value, UNITS[quantity])
        for name, values in STATES.items() for quantity, value in values.items()
    ]
    rows += [("performance", "plant", quantity, value, unit) for quantity, (value, unit) in PERFORMANCE.items()]
    ref = pd.DataFrame(rows, columns=INDEX + ["value", "unit_of_measure"])
    ref["source"] = "Table 3 (RefProp)"
    ref["model_atol"] = nan
    ref["note"] = ""
    for state, (tolerance, reason) in DESIGN_ROW_TOLERANCES.items():
        ref.loc[(ref["item"] == state) & (ref["quantity"] == "T"), ["model_atol", "note"]] = [tolerance, reason]
    deviation = [DEVIATIONS.get(quantity, DEVIATIONS.get(item)) for item, quantity in zip(ref["item"], ref["quantity"])]
    ref["note"] = [note or row_note for note, row_note in zip(deviation, ref["note"])]
    return ref.set_index(INDEX).sort_index()


def reference_fig6():
    """Curves of Fig. 6 at the digitized mass flows."""
    long = FIG6.stack().rename("value").reset_index()
    long.columns = ["m_LHT", "quantity", "value"]
    long["table"] = "fig6"
    long["item"] = [f"m_LHT {m}" for m in long["m_LHT"]]
    long["unit_of_measure"] = long["quantity"].map(UNITS)
    long["source"] = "Fig. 6 (digitized)"
    long["note"] = ""
    return long.drop(columns="m_LHT").set_index(INDEX).sort_index()

"""Reference of the trigeneration benchmark: Schifflechner et al. (2023),
geothermal trigeneration with an ORC, district heating and a LiBr-water
absorption chiller. The validation cases of the ORC and the chiller and the
COP curve of the chiller are compared.
"""
from math import nan

import pandas as pd

SOURCE = (
    "C. Schifflechner, L. Kuhnert, L. Irrgang, F. Dawo, F. Kaufmann, C. Wieland, H. Spliethoff "
    "(2023), Geothermal trigeneration systems with Organic Rankine Cycles: Evaluation of "
    "different plant configurations considering part load behaviour, Renewable Energy 207, "
    "218-233, doi:10.1016/j.renene.2023.02.042"
)

# absorption chiller, section 2.2: temperatures in degC, heat in kW
CHILLER = {
    "T_evaporator": 5.0, "T_absorber": 30.0, "T_condenser": 30.0, "T_desorber": 80.0,
    "eta_SHEX": 0.5, "eta_RHEX": 0.8, "eta_pump": 1.0, "Q_evaporator": 1000.0,
}

# plant, Table 2: pressure in kPa, temperature differences in K. The brine
# pressure is not printed, the brine only has to stay liquid.
PLANT = {"p_brine": 2000.0, "td_superheat": 3.0, "td_min": 3.0}

# Table A1, validation of the chiller: temperatures in degC, pressure in kPa, heat in kW. Table A1 lists eta_SHEX twice,
# the second one (0) is the effectiveness of the refrigerant heat exchanger. Its T5 is the condensate temperature.
CHILLER_VALIDATION_INPUTS = {
    "T_absorber": 34.9, "T_vapor": 85.0, "T_condensate": 44.3, "T_evaporator": 6.0, "T_desorber": 90.0,
    "p_high": 9.66, "eta_SHEX": 0.522, "eta_RHEX": 0.0, "Q_desorber": 14.2,
}

# Table A3, validation of the ORC against Heberle et al. (2016): temperatures in degC, temperature differences in K. The
# superheating is not printed, the one of the plant is used. The brine flow is printed as 141 l/s in both papers, the
# results fit 141 kg/s.
ORC_VALIDATION = {
    "T_brine": 126.85, "m_brine": 141.0, "eta_turbine": 0.75, "eta_pump": 0.75,
    "T_cooling": 14.85, "dT_cooling": 5.0, "td_min": 5.0,
}

INDEX = ["table", "case", "item", "quantity"]

# Table A2, validation of the chiller: heat in kW, pump work in W. The Florides column holds the values of Table 3 of
# Florides et al. (2003), Table A2 reprints their absorber heat as -13.51 kW. The absorber heat of the paper's model is
# printed as -15.56 kW next to a deviation of 0.4 % from -13.51 kW, which gives -13.56 kW. Both papers print the pump
# work in kW. The COP is the ratio of the evaporator heat to the desorber heat, which is an input.
CHILLER_VALIDATION = pd.DataFrame([
    ("Q_evaporator", 10.00, 10.08, "kW"), ("Q_condenser", -10.78, -10.72, "kW"),
    ("Q_absorber", -13.42, -13.56, "kW"), ("W_pump", 0.29, 0.289, "W"),
], columns=["quantity", "Florides", "paper", "unit"]).set_index("quantity")

# Fig. 4: COP against the desorber temperature in degC, centre of the
# line in the figure rendered at 500 dpi. The reading tolerance is 0.005
# plus the slope of the curve times 0.5 K.
COP_CURVE = pd.DataFrame([
    (90.0, 0.827, 0.006), (85.0, 0.826, 0.006), (80.0, 0.824, 0.006), (75.0, 0.818, 0.006),
    (70.0, 0.803, 0.007), (67.5, 0.788, 0.009), (65.0, 0.761, 0.013), (62.5, 0.704, 0.021),
    (61.0, 0.633, 0.039),
], columns=["T_desorber", "COP", "atol"]).set_index("T_desorber")

# Table A4: turbine power in kW and reinjection temperature in K
ORC_VALIDATION_RESULTS = pd.DataFrame([
    ("P_turbine", 3679.0, 3705.0, "kW"), ("T_reinjection", 336.0, 339.0, "K"),
], columns=["quantity", "paper", "Heberle", "unit"]).set_index("quantity")

DESORBER_REASON = (
    "The desorber heat is an input and printed as 14.2 kW. Its rounding of 0.05 kW changes this value by {effect} kW."
)
CHILLER_ROWS = [
    # column, quantity, atol, model_atol, note
    ("Florides", "Q_evaporator", 0.005, 0.035, DESORBER_REASON.format(effect=0.035)),
    ("Florides", "Q_condenser", 0.005, nan, (
        "In the cycle of Florides et al. (2003), 2.5 % of the refrigerant leave the evaporator as liquid, and the "
        "vapor enters the condenser with 2628 kJ/kg instead of 2659 kJ/kg. Table A1 does not include the carryover."
    )),
    ("Florides", "Q_absorber", 0.005, nan, (
        "In the cycle of Florides et al. (2003), 2.5 % of the refrigerant leave the evaporator as liquid and enter the "
        "absorber. Table A1 does not include this. Table A2 reprints the value as -13.51 kW."
    )),
    ("Florides", "W_pump", 0.005, nan, ""),
    ("paper", "Q_evaporator", 0.005, 0.035, ""),
    ("paper", "Q_condenser", 0.005, 0.038, ""),
    ("paper", "Q_absorber", 0.005, 0.048, DESORBER_REASON.format(effect=0.048)),
    ("paper", "W_pump", 0.0005, nan, ""),
]
SUPERHEATING_REASON = (
    "The paper does not print the superheating at the turbine inlet. 3 K are used as in its trigeneration plants, 5 K "
    "reduce the power by 9 kW."
)
HEBERLE_POWER_REASON = (
    "Brine and cooling water temperature are printed rounded to 1 K. A change of 0.5 K changes the power by 40 kW."
)
HEBERLE_TEMPERATURE_REASON = (
    "The minimum temperature difference of the internal heat exchanger is not printed, 5 K are used. 2.5 K raise the "
    "reinjection temperature by 0.6 K. The brine and cooling water temperatures are printed rounded to 1 K, which "
    "changes it by 0.1 and 0.4 K, and the value itself is rounded to 1 K."
)
# half the last printed digit, the values of CHILLER_ROWS and Fig. 4 have their own
TOLERANCES = pd.DataFrame([
    ("COP", nan), ("Q", nan), ("W", nan), ("P", 0.5), ("T", 0.5),
], columns=["quantity", "atol"]).set_index("quantity")

PROPERTY_NOTE = "The properties of the lithium bromide solution (LiBr-water) are calculated after Patek and Klomfar."
NOTES_COP_CURVE = [
    PROPERTY_NOTE,
    "The coefficient of performance (COP) is read from the curve in Fig. 4 to about 0.005, plus the change of the "
    "curve over 0.5 K.",
    "The rich solution stays liquid in the solution heat exchanger, as in the equations of the paper, also at desorber "
    "temperatures above 87 degC, where it would start to boil.",
]
NOTES_CHILLER_VALIDATION = [
    PROPERTY_NOTE,
    "The case has the inputs of Table A1, which describe the chiller of Florides et al. (2003). Two sets of values are "
    "compared: the ones of Florides et al. and the ones of the paper's own model (Table A2).",
    "The evaporator heat, the condenser heat and the pump work of the paper's own model are 0.5 to 0.6 % higher than "
    "here. The cause is unknown.",
    "Table A2 prints the absorber heat of the paper's model as -15.56 kW and its deviation from Florides et al. as "
    "0.4 %. This deviation belongs to -13.56 kW, which is compared. It also prints the pump work in kW, the value is "
    "in W.",
    "The COP is not compared, because it is the ratio of the evaporator heat and the desorber heat, which is an input.",
]
BRINE_NOTE = (
    "The brine flow is printed as 141 l/s in both papers. The printed turbine power fits 141 kg/s, with 141 l/s "
    "(132.3 kg/s) it is 6 % lower."
)
PRESSURE_NOTE = "The evaporation pressure is the one with the highest turbine power, as in the paper."
NOTES_ORC_STANDALONE = [
    "The paper does not state whether its cycle has an internal heat exchanger. The printed reinjection temperature "
    "fits a cycle without one.",
    PRESSURE_NOTE,
    BRINE_NOTE,
]
NOTES_ORC_HEBERLE = [
    "The cycle of Heberle et al. (2016) has an internal heat exchanger and saturated vapor at the turbine inlet. Its "
    "minimum temperature difference is not printed, 5 K are used.",
    PRESSURE_NOTE,
    BRINE_NOTE,
]


def _frame(rows):
    columns = INDEX + ["value", "unit_of_measure", "source", "atol", "model_atol", "note"]
    return pd.DataFrame(rows, columns=columns).set_index(INDEX).sort_index()


def reference_chiller_validation():
    """Heat flows and pump work of Florides et al. and of the paper."""
    rows = []
    for column, quantity, atol, model_atol, note in CHILLER_ROWS:
        value, unit = CHILLER_VALIDATION.loc[quantity, [column, "unit"]]
        original = column == "Florides" and quantity == "Q_absorber"
        source = "Florides et al., Table 3" if original else "Table A2"
        key = (column, "validation", quantity, quantity[0])
        rows.append((*key, value, unit, source, atol, model_atol, note))
    return _frame(rows)


def reference_cop_curve():
    """COP against the desorber temperature (Fig. 4)."""
    return _frame([
        ("Fig. 4", "cop", f"{T:g} degC", "COP", data["COP"], "-", "Fig. 4", data["atol"], nan, "")
        for T, data in COP_CURVE.iterrows()
    ])


def reference_orc(column):
    """Turbine power and reinjection temperature of Table A4: "paper" for
    the model of the paper or "Heberle"."""
    model_tolerances = {
        ("paper", "P_turbine"): (10.0, SUPERHEATING_REASON),
        ("Heberle", "P_turbine"): (40.0, HEBERLE_POWER_REASON),
        ("Heberle", "T_reinjection"): (1.2, HEBERLE_TEMPERATURE_REASON),
    }
    rows = []
    for quantity, data in ORC_VALIDATION_RESULTS.iterrows():
        model_atol, reason = model_tolerances.get((column, quantity), (nan, ""))
        key = (column, "validation", quantity, quantity[0])
        rows.append((*key, data[column], data["unit"], "Table A4", nan, model_atol, reason))
    return _frame(rows)

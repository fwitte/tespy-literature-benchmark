"""Reference of the Hellisheidi benchmark: Manfrida et al. (2023),
supplementary material, Tables A4 (streams) and A6 (powers and heat flows)."""
import pandas as pd

SOURCE = (
    "G. Manfrida, L. Talluri, P. Ungar, C. Zuffi, M. Díaz-Ramírez, H. Leiva, "
    "M. D. Mainar-Toledo, S. Jokull (2023), Exergo-economic and exergo-environmental "
    "assessment of two large CHP geothermal power plants, Geothermics 113, "
    "102758, doi:10.1016/j.geothermics.2023.102758, supplementary material"
)
INDEX = ["table", "item", "quantity"]
UNITS = {"m": "kg/s", "T": "degC", "x": "-", "W": "kW", "Q": "kW", "W_net": "kW"}

# Table A4 as printed. Not compared are the inputs, the pressures (all follow
# from the inputs), saturation temperatures, and mass flows that repeat the
# one of another stream or are the sum of two others.
MASS_FLOW = {
    "3": "503", "8": "75.53", "18": "12222", "20": "2934", "26": "178.4", "27": "23.24",
    "28": "17938", "30": "2890",
}
TEMPERATURE = {"12": "89.17", "17": "34.45", "23": "28.24"}
QUALITY = {"2": "0.4381", "4": "0.8549", "7": "0.1171", "9": "0.8749"}
# Table A6 as printed
POWER = {
    "HP turbines": "271787", "LP turbine": "33005",
    "pump 1": "51.56", "pump 2": "1394", "pump 3": "7.991", "pump 4": "329.6",
}
HEAT = {
    "DH condenser HP and condenser HP": "1029000", "condenser LP": "159236", "HE for DH": "74631",
    "district heating": "133000",
}
NET_POWER = {"plant": "303009"}

WELL_REASON = (
    "property data: Table A4 has a well enthalpy of 1645.2 kJ/kg, CoolProp 1644.96 kJ/kg, which gives 0.03 % less "
    "steam in the HP separator and 0.03 % more in the LP separator"
)
COOLING_WATER_REASON = (
    "the cooling water outlet temperatures are inputs with two decimals, which leaves the flow open by up to 0.04 %, "
    "and the steam flow differs by 0.03 %"
)
PUMP_REASON = "the pressures of the pump are inputs with three decimals, which leaves its power open by up to 0.1 %"
AIR_REASON = (
    "property data: the enthalpy rise of the humid air is 58.92 kJ/kg in Table A4 and 59.13 kJ/kg (0.36 % more) with "
    "CoolProp"
)
BLOWDOWN_REASON = (
    "the blowdown is the condensate minus the evaporated water, which is 0.3 % higher than in Table A4 because of the "
    "property data of the humid air"
)
WATER_REASON = "property data: the enthalpy rise of the water between the input temperatures differs by 0.005 %"
# rounding: half of the last printed digit, see reference()
TOLERANCES = pd.DataFrame([
    ("m", 0.0, 0.0005, WELL_REASON),
    ("T", 0.01, 0.0, "follows from the mass flows and from input temperatures with two decimals"),
    ("x", 0.00015, 0.0, WELL_REASON),
    ("W", 0.0, 0.0005, WELL_REASON),
    ("Q", 0.0, 0.0005, WELL_REASON),
    ("W_net", 0.0, 0.0005, WELL_REASON),
], columns=["quantity", "model_atol", "model_rtol", "reason"]).set_index("quantity")

# model tolerance and its reason where they differ from the one of the quantity
MODEL_TOLERANCES = {
    ("states", "18", "m"): (0.0, 0.0007, COOLING_WATER_REASON),
    ("states", "20", "m"): (0.0, 0.0007, COOLING_WATER_REASON),
    ("states", "28", "m"): (0.0, 0.0045, AIR_REASON),
    ("states", "30", "m"): (0.0, 0.0045, AIR_REASON),
    # 0.3 % of the evaporated water plus the difference of the condensate
    ("states", "26", "m"): (1.15, 0.0, BLOWDOWN_REASON),
    ("states", "27", "m"): (0.18, 0.0, BLOWDOWN_REASON),
    ("performance", "pump 1", "W"): (0.0, 0.0013, PUMP_REASON),
    ("performance", "pump 2", "W"): (0.0, 0.0013, PUMP_REASON),
    # the first value is the rounding to MW
    ("performance", "DH condenser HP and condenser HP", "Q"): (500.0, 0.0005, WELL_REASON),
    ("performance", "HE for DH", "Q"): (0.0, 0.0001, WATER_REASON),
}
PUMP_4_NOTE = "the rounding of the input pressures explains up to 0.1 %, the cause of the rest is not known"
# printed in kW, but rounded to MW
ROUNDED_TO_MW = [
    ("performance", "DH condenser HP and condenser HP", "Q"), ("performance", "district heating", "Q"),
]

NOTES = [
    "The geothermal fluid is pure water, the non-condensable gases of the plant are not part of the stream table.",
    "The paper gives no power of the cooling tower fans. The net power of Table A6 is the power of the turbines minus "
    "that of the four pumps, the same balance is used here.",
    "Table A6 lists one heat flow for the condenser HP. It is the heat of the DH condenser HP and the condenser HP "
    "together, which the states of Table A4 confirm.",
    "The paper does not name its property data.",
]


def _half_digit(text):
    """Half a unit of the last printed digit."""
    decimals = len(text.split(".")[1]) if "." in text else 0
    return 0.5 * 10 ** -decimals


def reference():
    rows = [("states", state, "m", text, "Table A4", "connection") for state, text in MASS_FLOW.items()]
    rows += [("states", state, "T", text, "Table A4", "connection") for state, text in TEMPERATURE.items()]
    rows += [("states", state, "x", text, "Table A4", "connection") for state, text in QUALITY.items()]
    rows += [("performance", item, "W", text, "Table A6", "component") for item, text in POWER.items()]
    rows += [("performance", item, "Q", text, "Table A6", "component") for item, text in HEAT.items()]
    rows += [("performance", item, "W_net", text, "Table A6", "network") for item, text in NET_POWER.items()]
    ref = pd.DataFrame(rows, columns=INDEX + ["text", "source", "kind"]).set_index(INDEX).sort_index()
    ref["value"] = ref["text"].astype(float)
    ref["atol"] = ref["text"].map(_half_digit)
    ref["unit_of_measure"] = ref.index.get_level_values("quantity").map(UNITS)
    ref["note"] = ""
    ref["model_atol"], ref["model_rtol"] = float("nan"), float("nan")
    for key, (model_atol, model_rtol, reason) in MODEL_TOLERANCES.items():
        ref.loc[key, ["model_atol", "model_rtol", "note"]] = model_atol, model_rtol, reason
    ref.loc[("performance", "pump 4", "W"), "note"] = PUMP_4_NOTE
    ref.loc[ROUNDED_TO_MW, "atol"] = 500.0
    ref.loc[("performance", "district heating", "Q"), "kind"] = "network"
    return ref.drop(columns="text")

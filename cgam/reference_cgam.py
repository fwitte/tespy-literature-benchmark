"""Reference of the CGAM benchmark: Ebsilon Professional results of the CGAM
exergy model of Witte et al. (2022)."""
import pandas as pd

SOURCE = (
    "F. Witte, K. Shawky, M. Hofmann (2022), CGAM-Model-Exergy-in-TESPy, "
    "doi:10.5281/zenodo.6592257, and M. Hofmann, F. Witte, K. Shawky, I. Tuschy, "
    "G. Tsatsaronis (2022), TESPy: The implementation and validation of the "
    "chemical exergy, Proceedings of ECOS 2022, 257-268, doi:10.14279/depositonce-20664, "
    "plant data of A. Bejan, G. Tsatsaronis, "
    "M. Moran (1996), Thermal Design and Optimization, Wiley"
)
INDEX = ["table", "item", "quantity"]
UNITS = {"m": "kg/s", "T": "K", "P": "MW", "y_N2": "-", "y_O2": "-", "y_CO2": "-", "y_H2O": "-"}
SOURCE_TABLE = "Ebsilon results (validation/ebsilon/cgam-ebsilon-results.csv)"

# Results of the calculation. Not compared are the inputs (states 1, 3, 4 and
# 8, all pressures), the water states at saturation or a fixed distance to it
# and the flue gas flow, which is the sum of air and fuel. The turbine power is
# the compressor power plus the net power, which is an input.
MASS_FLOW = {"1": 90.95607457, "10": 1.644320438}
TEMPERATURE = {"2": 611.0017687, "5": 1010.9922, "6": 794.2475402, "6p": 532.4008782, "7": 430.0422698}
FLUE_GAS = {"y_N2": 0.75057, "y_O2": 0.13691, "y_CO2": 0.03157, "y_H2O": 0.08095}
POWER = {"AC": 29.659712}

GAS_REASON = (
    "different ideal gas property data: between the states of the Ebsilon table the enthalpy differences of CoolProp "
    "deviate by up to 0.14 %"
)
# rounding: last printed digit of the Ebsilon export
TOLERANCES = pd.DataFrame([
    ("m", 5e-9, 0.0, 0.0, 0.002, GAS_REASON),
    ("T", 5e-8, 0.0, 0.6, 0.0, GAS_REASON),
    ("P", 5e-7, 0.0, 0.0, 0.002, GAS_REASON),
    ("y_N2", 5e-6, 0.0, 0.00015, 0.0, "follows from the 0.16 % higher fuel to air ratio"),
    ("y_O2", 5e-6, 0.0, 0.00015, 0.0, "follows from the 0.16 % higher fuel to air ratio"),
    ("y_CO2", 5e-6, 0.0, 0.00015, 0.0, "follows from the 0.16 % higher fuel to air ratio"),
    ("y_H2O", 5e-6, 0.0, 0.00015, 0.0, "follows from the 0.16 % higher fuel to air ratio"),
], columns=["quantity", "atol", "rtol", "model_atol", "model_rtol", "reason"]).set_index("quantity")

NOTES = [
    "The reference is the export of an Ebsilon model with the same inputs, printed with up to ten digits. The "
    "comparison therefore shows the difference of the property data: Ebsilon uses its own ideal gas data, TESPy ideal "
    "mixtures of CoolProp pure fluids.",
]


def reference():
    rows = [("states", state, "m", value, "connection") for state, value in MASS_FLOW.items()]
    rows += [("states", state, "T", value, "connection") for state, value in TEMPERATURE.items()]
    rows += [("states", "7", quantity, value, "connection") for quantity, value in FLUE_GAS.items()]
    rows += [("power", component, "P", value, "component") for component, value in POWER.items()]
    ref = pd.DataFrame(rows, columns=INDEX + ["value", "kind"])
    ref["unit_of_measure"] = ref["quantity"].map(UNITS)
    ref["source"], ref["note"] = SOURCE_TABLE, ""
    return ref.set_index(INDEX)[["value", "unit_of_measure", "source", "note", "kind"]]

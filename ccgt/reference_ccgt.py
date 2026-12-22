"""Reference of the combined cycle benchmark: Liu and Karimi (2018), design
of the example plant (Table 1)."""
import pandas as pd

SOURCE = (
    "Z. Liu, I. A. Karimi (2018), Simulation and optimization of a combined "
    "cycle gas turbine power plant for part-load operation, Chemical "
    "Engineering Research and Design 131, 29-40, "
    "doi:10.1016/j.cherd.2017.12.009"
)
INDEX = ["table", "item", "quantity"]

# Table 1. The total power is the sum of both powers. The efficiencies repeat
# the powers, because the heating value is calculated from the printed gas
# turbine power, efficiency and fuel flow. All three are not compared.
DESIGN = {
    "P_GT": (257.2, "MW"), "P_ST": (136.4, "MW"), "T_combustor_out": (1405.0, "degC"),
    "T_turbine_out": (615.0, "degC"), "T_LP_turbine_in": (312.5, "degC"), "T_stack": (99.7, "degC"),
}

BLEED_REASON = (
    "the paper does not print the pressures of the cooling air bleeds, taking them one compressor stage earlier or "
    "later changes the result by {}"
)
# rounding: one decimal in Table 1. Model tolerances: change of the result
# with the assumption or the rounding of the inputs named in the reason
TOLERANCES = pd.DataFrame([
    ("P_GT", 0.05, 0.0, 1.3, 0.0, BLEED_REASON.format("1.3 MW")),
    ("P_ST", 0.05, 0.0, 0.6, 0.0, BLEED_REASON.format("0.6 MW")),
    ("T_combustor_out", 0.05, 0.0, 2.5, 0.0,
     "rounding of the printed inputs (air and fuel flow, pressure ratio, efficiencies), together up to 2.5 K"),
    ("T_turbine_out", 0.05, 0.0, 1.7, 0.0, BLEED_REASON.format("1.7 K")),
    ("T_LP_turbine_in", 0.05, 0.0, 1.4, 0.0,
     "the LP steam pressure is printed as 4.0 bar, its rounding changes the temperature by 1.4 K"),
    ("T_stack", 0.05, 0.0, 0.05, 0.0, ""),
], columns=["quantity", "atol", "rtol", "model_atol", "model_rtol", "reason"]).set_index("quantity")

STACK_NOTE = (
    "These values of Table 1 do not fit together in our calculation: a stack at 99.7 degC releases 38.1 MW in the LP "
    "economizer, the printed approach temperature of 34.7 K allows 29.1 MW"
)

NOTES = [
    "The paper does not print the fuel composition. The model burns methane diluted with nitrogen, with the lower "
    "heating value of 47.44 MJ/kg that follows from the printed gas turbine power, efficiency and fuel flow. The "
    "efficiencies of Table 1 therefore repeat the powers and are not compared.",
    "Assumed, because the paper does not print them: equal pressure ratios of the compressor stages and of the turbine "
    "stages, the pressures of the cooling air bleeds and the points where the cooling air is mixed into the hot gas.",
    "The stack temperature is 13 K above the paper. Heat balance of the low pressure (LP) economizer in the model: the "
    "flue gas (649.7 kg/s) enters at 154.7 degC, 10 K (the printed pinch) above the saturation temperature of the LP "
    "drum. The water (99.1 kg/s) enters at 40.1 degC and leaves at 110.0 degC, 34.7 K (the printed approach) below "
    "saturation, and takes 29.1 MW. Cooling the flue gas to 99.7 degC releases 38.1 MW and heats the same water to "
    "131 degC, which is an approach of 13 K.",
    "The steam turbine power is the generator output without the power of the pumps.",
]


def reference():
    rows = [("design", "plant", quantity, value, unit) for quantity, (value, unit) in DESIGN.items()]
    ref = pd.DataFrame(rows, columns=INDEX + ["value", "unit_of_measure"])
    ref["source"] = "Table 1"
    ref["note"] = ref["quantity"].map({"T_stack": STACK_NOTE}).fillna("")
    return ref.set_index(INDEX)[["value", "unit_of_measure", "source", "note"]]

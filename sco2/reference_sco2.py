"""Reference of the sCO2 benchmark: Alfani et al. (2021), simple
recuperated cycle with recuperator bypass (SRCB) for waste heat recovery.

Design: assumptions of Table 2, optimum of Table 5, sizing results of Table
6. Part load: Table 10, the strategies S3 (variable CO2 inventory) and S5
(constant inventory) at 90, 70, 50 and 30 % of the flue gas flow. Both keep
the stack temperature at its minimum of 150 degC.
"""
import pandas as pd

SOURCE = (
    "D. Alfani, M. Binotti, E. Macchi, P. Silva, M. Astolfi (2021), sCO2 power "
    "plants for waste heat recovery: design optimization and part-load "
    "operation strategies, Applied Thermal Engineering 195, 117013, "
    "doi:10.1016/j.applthermaleng.2021.117013 (accepted manuscript)"
)
INDEX = ["table", "point", "item", "quantity"]

# Table 2 and the optimum of the SRCB configuration in Table 5
DESIGN_INPUTS = {
    "m_flue_gas": 50.0, "T_flue_gas": 550.0, "T_stack": 150.0, "cp_flue_gas": 1.15,
    "T_compressor_in": 33.0, "p_min": 79.88, "p_max": 250.0, "T_turbine_in": 411.17,
    "dT_recuperator_hot_end": 10.0, "dT_recuperator_pinch": 10.0,
    "dp_phe": 2.0, "pr_hru": 0.995, "pr_recuperator_hot": 0.99,
    "eta_turbine": 0.85, "eta_compressor": 0.80, "eta_water_pump": 0.75, "eta_electric": 0.964,
    "T_cooling_water": 20.0, "dT_cooling_water": 7.0, "dp_cooling_water": 1.5,
}

# Tables 5 and 6, SRCB: (item, quantity, value, unit, source)
DESIGN = pd.DataFrame([
    ("plant", "eta_cycle", 27.44, "%", "Table 5"),
    ("turbine", "P_el", 9.19, "MW", "Table 5"),
    ("compressor", "P_el", 2.77, "MW", "Table 5"),
    ("cooling_water_pump", "P_aux", 113.55, "kW", "Table 5"),
    ("turbine", "m", 87.18, "kg/s", "Table 5"),
    ("bypass", "m", 25.53, "kg/s", "Table 5"),
    ("cooling_water", "m", 550.71, "kg/s", "Table 5"),
    ("hru", "Q", 16.14, "MW", "Table 6"),
    ("hru", "dT_mean", 27.00, "K", "Table 6"),
    ("recuperator", "Q", 22.52, "MW", "Table 6"),
    ("recuperator", "dT_mean", 18.38, "K", "Table 6"),
    ("bhe", "Q", 9.33, "MW", "Table 6"),
    ("bhe", "dT_mean", 64.76, "K", "Table 6"),
    ("phe", "Q", 13.67, "MW", "Table 6"),
    ("phe", "dT_mean", 82.30, "K", "Table 6"),
], columns=["item", "quantity", "value", "unit_of_measure", "source"])

# heat transfer data of Tables 4 and 6 for the part-load scaling: overall
# coefficient on the internal area, internal and plain external area, the
# coefficient of the outer fluid (flue gas, cooling water) and the ratio
# of finned to plain external area
HEAT_TRANSFER = pd.DataFrame([
    ("phe", 981.29, 208.76, 272.27, 125.0, 12.0),
    ("bhe", 718.47, 224.31, 288.71, 125.0, 12.0),
    ("hru", 3790.16, 180.39, 202.00, 7500.0, 12.0),
], columns=["heat_exchanger", "U_int", "A_int", "A_ext", "htc_ext", "fin_ratio"]).set_index("heat_exchanger")

# Table 10: (strategy, load in %), inputs of the part-load cases and results
PART_LOAD = pd.DataFrame([
    ("S3", 90, 90.9, 27.7, 5.81, 0.07, 5.74, 414.93, 233.64, 79.69, 2.93, 85.0, 80.2, -87.05),
    ("S3", 70, 70.7, 27.7, 4.49, 0.03, 4.46, 417.96, 201.20, 78.29, 2.57, 84.9, 80.1, -303.03),
    ("S3", 50, 48.4, 26.5, 3.06, 0.01, 3.05, 415.24, 169.04, 77.51, 2.18, 84.0, 80.0, -521.29),
    ("S3", 30, 25.1, 23.0, 1.59, 0.00, 1.58, 393.18, 138.16, 76.78, 1.80, 80.4, 79.5, -788.99),
    ("S5", 90, 90.3, 27.5, 5.76, 0.06, 5.70, 417.90, 234.94, 83.00, 2.83, 85.0, 80.2, 0.0),
    ("S5", 70, 67.3, 26.4, 4.26, 0.01, 4.25, 424.02, 208.52, 90.00, 2.32, 84.5, 80.0, 0.0),
    ("S5", 50, 43.2, 23.7, 2.73, 0.00, 2.72, 424.48, 182.48, 96.85, 1.88, 82.2, 80.0, 0.0),
    ("S5", 30, 20.0, 18.3, 1.26, 0.00, 1.26, 418.77, 153.16, 102.50, 1.49, 76.1, 79.1, 0.0),
], columns=[
    "strategy", "load", "P_net_normalized", "eta_plant", "P_gross", "P_aux", "P_net",
    "T_turbine_in", "p_max", "p_min", "pressure_ratio", "eta_turbine", "eta_compressor",
    "inventory_change",
]).set_index(["strategy", "load"])
LOADS = [90, 70, 50, 30]

# compared at part load. The gross power is the sum of both, the plant
# efficiency and the normalised net power are ratios of the net power to
# constants.
PART_LOAD_RESULTS = {"P_aux": "MW", "P_net": "MW"}

# half of the last printed digit. Model tolerances of the design: effect of a
# pressure drop of 0.2 bar on the cold side of the recuperator, which the
# paper calculates but does not print
RECUPERATOR_REASON = (
    "The paper calculates a pressure drop on the cold side of the recuperator but does not print it, TESPy neglects it"
)
DESIGN_TOLERANCES = pd.DataFrame([
    ("eta_cycle", 0.005, 0.0, None, ""),
    ("P_el", 0.005, 0.0, None, ""),
    ("P_aux", 0.005, 0.0, None, ""),
    ("m", 0.005, 0.0, 0.028, RECUPERATOR_REASON),
    ("Q", 0.005, 0.0, 0.012, RECUPERATOR_REASON),
    ("dT_mean", 0.005, 0.0, 0.035, RECUPERATOR_REASON),
], columns=["quantity", "atol", "rtol", "model_atol", "reason"]).set_index("quantity").astype({"model_atol": float})
# part load: 5 % more or less UA of the recuperator change the net power by
# about 0.02 MW
PART_LOAD_TOLERANCES = pd.DataFrame([
    ("P_aux", 0.005, 0.0, None, ""),
    (
        "P_net", 0.005, 0.0, 0.02,
        "The heat exchangers scale their design UA with the mass flows, the paper uses a geometry it does not publish",
    ),
], columns=["quantity", "atol", "rtol", "model_atol", "reason"]).set_index("quantity").astype({"model_atol": float})

COOLING_WATER_NOTE = (
    "The pump heats the cooling water in TESPy, so that 0.8 % more water is needed. The value of the paper follows "
    "from 7 K temperature rise in the heat rejection unit alone"
)
# electric power of the cooling water pump in MW with 10 % less UA of the
# heat rejection unit than in the model
P_AUX_SMALLER_COOLER = {
    ("S3", 90): 0.725, ("S3", 70): 0.072, ("S3", 50): 0.0052, ("S5", 90): 0.174, ("S5", 70): 0.007,
}

DESIGN_NOTES = [
    "The mean temperature differences of Table 6 are compared with the mean over 30 sections of equal duty.",
    "The cooling water pump needs 1.6 % more power than in the paper. The larger water flow explains 0.8 %, the "
    "cause of the rest is unknown.",
    "The cause of the lower cycle efficiency (0.02 percentage points) is unknown.",
    "The mean temperature difference of the heat rejection unit is 22.0 K instead of 27.0 K, the cause is "
    "unknown.",
]
PART_LOAD_NOTES = [
    "The paper uses turbomachinery maps and heat exchanger geometries that are not published. In TESPy the cycle "
    "pressures, the turbine inlet temperature and the isentropic efficiencies of Table 10 are inputs, and the heat "
    "exchangers scale their design UA (heat transfer coefficient times area) with the mass flows.",
    "The paper keeps the stack at 150 degC and mixes both CO2 branches at the same temperature. With the scaled heat "
    "exchangers both conditions together have no solution. The TESPy model keeps the stack temperature and lets the "
    "branches mix at temperatures that differ by 2 to 8 K.",
]
INVENTORY_NOTE = (
    "The CO2 inventory is not modelled, because the component volumes are not printed. The minimum pressure that "
    "results from the constant inventory is an input."
)


def design_reference():
    """Reference table of the design."""
    ref = DESIGN.copy()
    ref["table"], ref["point"] = "design", 100
    ref["note"] = ""
    ref.loc[ref["item"] == "cooling_water", "note"] = COOLING_WATER_NOTE
    return ref.set_index(INDEX)[["value", "unit_of_measure", "source", "note"]]


def part_load_reference(strategy):
    """Reference table of the four loads of a strategy ("S3" or "S5")."""
    rows = []
    for load in LOADS:
        for quantity, unit in PART_LOAD_RESULTS.items():
            power = P_AUX_SMALLER_COOLER.get((strategy, load)) if quantity == "P_aux" else None
            note = "" if power is None else (
                "Simplification of the TESPy model: the UA of the heat rejection unit is scaled with the mass flows. "
                f"The pump power reacts strongly to it, 10 % less UA gives {power:g} MW"
            )
            rows.append((
                "part_load", f"{strategy} {load}", "plant", quantity, PART_LOAD.loc[(strategy, load), quantity], unit,
                "Table 10", note,
            ))
    columns = INDEX + ["value", "unit_of_measure", "source", "note"]
    return pd.DataFrame(rows, columns=columns).set_index(INDEX)

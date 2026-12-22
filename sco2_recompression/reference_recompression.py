"""Reference of the sCO2 recompression benchmark: Dyreby (2014), designs
of 10 MW simple and recompression cycles (Tables 6.1 and 6.2).

The thesis prints no table of off-design results (they are plots, mostly
from an optimiser), so only the design points are compared.
"""
import pandas as pd

SOURCE = (
    "J. J. Dyreby (2014), Modeling the Supercritical Carbon Dioxide Brayton "
    "Cycle with Recompression, PhD thesis, University of Wisconsin-Madison"
)
INDEX = ["table", "design", "item", "quantity"]

# common inputs of both tables
COMMON = {
    "P_net": 10.0, "T_turbine_in": 550.0, "p_max": 250.0, "eta_compressor": 0.89,
    "eta_recompressor": 0.89, "eta_turbine": 0.93, "pr": 0.99,
}

# inputs: compressor inlet temperature in degC and pressure in bar,
# conductance of the low and the high temperature recuperator in MW/K (the
# simple cycle has one recuperator, listed as the low temperature one),
# recompression fraction;
# results: minimum temperature difference of the recuperators in K, turbine
# mass flow in kg/s, thermal efficiency in %
DESIGNS = pd.DataFrame([
    ("simple_32", "Table 6.1", 32, 80, 1.5, None, None, 1.4, None, 82.8, 41.6),
    ("recompression_32", "Table 6.1", 32, 80, 1.7, 1.3, 0.383, 5.2, 5.0, 98.5, 47.4),
    ("simple_50", "Table 6.1", 50, 90, 1.5, None, None, 3.7, None, 114.3, 38.8),
    ("recompression_50", "Table 6.1", 50, 100, 1.5, 1.5, 0.258, 7.2, 11.4, 134.2, 41.8),
    ("optimal_32", "Table 6.2", 32, 77, 1.74, 1.26, 0.3752, 5.3, 5.1, 96.8, 47.7),
    ("optimal_40", "Table 6.2", 40, 90, 1.59, 1.41, 0.3266, 7.2, 7.7, 114.5, 45.0),
    ("optimal_50", "Table 6.2", 50, 100, 1.52, 1.48, 0.2578, 7.2, 11.4, 134.2, 41.8),
], columns=[
    "design", "source", "T_compressor_in", "p_min", "UA_LT", "UA_HT", "recompression_fraction",
    "dT_min_LT", "dT_min_HT", "m_turbine", "eta_thermal",
]).set_index("design")
RESULTS = {"dT_min_LT": "K", "dT_min_HT": "K", "m_turbine": "kg/s", "eta_thermal": "%"}

# half of the last printed digit
TOLERANCES = pd.DataFrame(
    [(quantity, 0.05, 0.0) for quantity in RESULTS], columns=["quantity", "atol", "rtol"]
).set_index("quantity")

# Model tolerances of single values. The recuperators are divided into 15
# sub-heat exchangers here, the thesis says "10 to 20" without giving the
# number of its tables: with 10 to 20 the results of the simple cycle at
# 32 degC vary by 0.26 K and by 0.07 percentage points. The conductances of
# Table 6.1 have two digits: 0.02 MW/K more in one recuperator and less in
# the other one moves the minimum temperature differences by up to 0.3 K.
SUB_HEAT_EXCHANGERS_REASON = "The thesis gives no exact number of sub-heat exchangers (10 to 20), the model uses 15"
CONDUCTANCE_REASON = "The conductances of the two recuperators are printed with two digits only"
MODEL_TOLERANCES = {
    ("simple_32", "dT_min_LT"): (0.25, SUB_HEAT_EXCHANGERS_REASON),
    ("simple_32", "eta_thermal"): (0.10, SUB_HEAT_EXCHANGERS_REASON),
    ("recompression_32", "dT_min_LT"): (0.3, CONDUCTANCE_REASON),
    ("recompression_32", "dT_min_HT"): (0.3, CONDUCTANCE_REASON),
    ("recompression_50", "dT_min_HT"): (0.3, CONDUCTANCE_REASON),
}

NOTES = [
    "The thesis uses its own property library, which is fitted to the Span-Wagner equation of state, TESPy uses "
    "CoolProp.",
    "Turbine nozzle areas, rotor diameters and shaft speeds are not compared.",
    "The off-design results of the thesis are only available as plots and are not modelled.",
]


def reference():
    """Reference table of all designs."""
    rows = [
        (
            "design", name, "cycle", quantity, design[quantity], unit, design["source"],
            *MODEL_TOLERANCES.get((name, quantity), (None, ""))
        )
        for name, design in DESIGNS.iterrows() for quantity, unit in RESULTS.items()
        if not pd.isna(design[quantity])
    ]
    columns = INDEX + ["value", "unit_of_measure", "source", "model_atol", "note"]
    ref = pd.DataFrame(rows, columns=columns).astype({"model_atol": float})
    return ref.set_index(INDEX)

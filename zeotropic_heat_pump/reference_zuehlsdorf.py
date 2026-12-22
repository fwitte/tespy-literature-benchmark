"""Reference of the heat pump benchmark with pure and zeotropic working
fluids: Zühlsdorf et al. (2017), Table 2."""
import pandas as pd

SOURCE = (
    "B. Zühlsdorf, J. K. Jensen, S. Cignitti, C. Madsen, B. Elmegaard (2017), "
    "Improving efficiency of heat pumps by use of zeotropic mixtures for "
    "different temperature glides, Proceedings of ECOS 2017, San Diego"
)
INDEX = ["table", "item", "quantity"]
BACK_END = "REFPROP"
# heat source outlet temperature of the cases in degC
CASES = {"I": 35.0, "II": 30.0, "III": 25.0, "IV": 20.0}
UNITS = {"COP": "-", "p_evaporation": "bar", "p_condensation": "bar"}

# Table 2: case, label, composition in mass fractions (CoolProp names), COP,
# evaporation and condensation pressure in bar, superheating raised against
# wet compression
TABLE2 = pd.DataFrame([
    ("I", "Propylene", {"Propylene": 1}, 5.85, 13.1, 35.7, False),
    ("I", "DME", {"DME": 1}, 5.84, 6.8, 22.6, False),
    ("I", "Propane", {"Propane": 1}, 5.82, 10.8, 31.1, False),
    ("I", "Butane", {"n-Butane": 1}, 5.38, 2.5, 11.0, True),
    ("I", "Isobutane", {"IsoButane": 1}, 5.34, 3.6, 14.4, True),
    ("I", "Pentane", {"n-Pentane": 1}, 4.91, 0.6, 4.1, True),
    ("II", "10 % CO2 - 90 % DME", {"CO2": 0.1, "DME": 0.9}, 5.62, 7.5, 25.1, False),
    ("II", "50 % DME - 50 % Butane", {"DME": 0.5, "n-Butane": 0.5}, 5.61, 4.8, 17.3, False),
    ("II", "10 % Ethane - 90 % Propane", {"Ethane": 0.1, "Propane": 0.9}, 5.60, 12.3, 35.9, False),
    ("II", "10 % Ethane - 90 % Propylene", {"Ethane": 0.1, "Propylene": 0.9}, 5.57, 14.5, 39.5, False),
    ("II", "DME", {"DME": 1}, 5.28, 5.9, 22.5, False),
    ("II", "Propylene", {"Propylene": 1}, 5.26, 11.5, 35.5, False),
    ("III", "30 % Propylene - 70 % Butane", {"Propylene": 0.3, "n-Butane": 0.7}, 5.40, 4.0, 15.0, False),
    ("III", "30 % Propane - 70 % Butane", {"Propane": 0.3, "n-Butane": 0.7}, 5.38, 3.9, 14.8, False),
    ("III", "10 % CO2 - 90 % DME", {"CO2": 0.1, "DME": 0.9}, 5.32, 7.0, 25.0, False),
    ("III", "80 % DME - 20 % Isopentane", {"DME": 0.8, "Isopentane": 0.2}, 5.31, 4.5, 17.2, False),
    ("III", "Pentane", {"n-Pentane": 1}, 4.81, 0.6, 4.1, True),
    ("III", "DME", {"DME": 1}, 4.80, 5.1, 22.3, False),
    ("IV", "20 % DME - 80 % Diethyl ether", {"DME": 0.2, "DiethylEther": 0.8}, 5.29, 1.2, 6.1, False),
    ("IV", "30 % DME - 70 % Pentane", {"DME": 0.3, "n-Pentane": 0.7}, 5.24, 1.2, 6.1, False),
    ("IV", "30 % DME - 70 % Isopentane", {"DME": 0.3, "Isopentane": 0.7}, 5.19, 1.7, 8.0, False),
    ("IV", "50 % Propylene - 50 % Butane", {"Propylene": 0.5, "n-Butane": 0.5}, 5.15, 5.0, 18.6, False),
    ("IV", "Isopentane", {"Isopentane": 1}, 4.41, 0.6, 5.0, True),
    ("IV", "DME", {"DME": 1}, 4.41, 4.4, 22.2, False),
], columns=["case", "fluid", "composition", "COP", "p_evaporation", "p_condensation", "wet_compression"])

# half of the last printed digit
TOLERANCES = pd.DataFrame([
    ("COP", 0.005, 0.0), ("p_evaporation", 0.05, 0.0), ("p_condensation", 0.05, 0.0),
], columns=["quantity", "atol", "rtol"]).set_index("quantity")

WET_COMPRESSION_NOTE = (
    "The paper raises the superheating of this fluid to avoid wet compression, but does not print its rule. The model "
    "raises it until the isentropic compression ends on the dew line."
)
# notes on deviations: (case, fluid, quantity)
DEVIATIONS = {
    ("II", "10 % Ethane - 90 % Propane", "p_condensation"): (
        "The 35.9 bar of Table 2 might be a misprint for 34.9 bar. COP and evaporation pressure fit to 34.9 bar."
    ),
}

NOTES = [
    "The compositions of Table 2 are mass fractions. With 50 % DME (dimethyl ether) and 50 % butane as mass fractions "
    "the model gives 4.77 bar and 17.27 bar (paper: 4.8 bar and 17.3 bar), as mole fractions 4.5 bar and 16.4 bar.",
    "Butane, isobutane, pentane and isopentane would be compressed into the two-phase region with a superheating of 5 "
    "K. The paper raises the superheating for these fluids but does not print the rule. The model raises it until the "
    "isentropic compression ends on the dew line. The COP is 0.06 to 0.27 below the paper for butane, isobutane and "
    "pentane and 0.11 above it for isopentane. The evaporation pressure of pentane is 15 % below the paper.",
    "The condensation pressure of 10 % ethane and 90 % propane is printed as 35.9 bar in the paper. This "
    "might be a misprint for 34.9 bar: the model gives 34.85 bar.",
    "The two mixtures of DME and isopentane deviate by 0.13 in the COP and by up to 0.7 bar in the pressures. The "
    "cause is unknown.",
    "Seven more values deviate slightly more than the rounding of the print, by up to 0.008 in the COP and 0.0504 bar "
    "in the pressures. The cause is unknown. For propylene, neither a different number of heat exchanger sections nor "
    "Refprop instead of CoolProp changes the results.",
]


def reference():
    """Compared values, index (table, item, quantity)."""
    rows = []
    for row in TABLE2.itertuples():
        for quantity, unit in UNITS.items():
            note = DEVIATIONS.get((row.case, row.fluid, quantity), "")
            if row.wet_compression:
                note = WET_COMPRESSION_NOTE
            value = getattr(row, quantity)
            rows.append((f"case {row.case}", row.fluid, quantity, value, unit, "Table 2", note))
    ref = pd.DataFrame(rows, columns=INDEX + ["value", "unit_of_measure", "source", "note"])
    return ref.set_index(INDEX).sort_index()

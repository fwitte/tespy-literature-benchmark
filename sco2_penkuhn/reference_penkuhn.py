"""Reference of the sCO2 cycles of Penkuhn and Tsatsaronis (2018): stream
temperatures of Table 5 and thermal efficiencies of Table 4."""
import pandas as pd

SOURCE = (
    "M. Penkuhn, G. Tsatsaronis (2018), Exergoeconomic analyses of different "
    "sCO2 cycle configurations, The 6th International Symposium - Supercritical "
    "CO2 Power Cycles, March 27-29, 2018, Pittsburgh, Pennsylvania, "
    "https://sco2symposium.com/papers2018/cycles/052_Paper.pdf"
)
INDEX = ["table", "item", "quantity"]

# Table 5 (p. 9): t in degC, p in bar
STATES = {
    "a": {
        "1": (35.00, 75.00), "2": (123.23, 258.40), "3": (385.88, 257.00), "4": (600.00, 250.00),
        "5": (457.14, 77.95), "6": (128.23, 75.15),
    },
    "b": {
        "1": (35.00, 75.00), "2": (123.23, 258.40), "3": (440.16, 257.00), "4": (600.00, 250.00),
        "5": (514.44, 77.95), "6": (128.23, 75.15), "10": (543.67, 161.82), "11": (600.00, 154.82),
    },
    "c": {
        "1": (35.00, 75.00), "2": (123.26, 258.40), "3": (433.63, 257.00), "4": (600.00, 250.00),
        "5": (456.95, 77.95), "6": (128.26, 75.15), "10": (128.26, 75.15), "11": (264.11, 257.51),
        "12": (264.11, 257.51), "13": (264.11, 257.51), "14": (269.11, 76.94), "15": (128.26, 75.15),
    },
    "d": {
        "1": (35.00, 75.00), "2": (48.08, 90.71), "3": (386.74, 257.00), "4": (600.00, 250.00),
        "5": (457.14, 77.95), "6": (70.26, 75.15), "10": (48.08, 90.71), "11": (35.00, 90.56),
        "12": (65.26, 258.40), "13": (48.08, 90.71), "14": (123.16, 257.70), "15": (123.16, 257.70),
        "16": (123.16, 257.70), "17": (128.19, 76.55),
    },
}
# Table 4 (p. 8)
EFFICIENCY = {"a": 37.85, "b": 38.31, "c": 40.61, "d": 42.58}

# temperatures the energy balances and machine efficiencies determine. The
# others are set (inlets of the first compressor and of the turbines), copies
# along a branch or follow from the 5 K of the recuperators. All pressures
# follow from the set pressures and pressure drops.
COMPARED = {
    "a": ("2", "3", "5"),
    "b": ("2", "3", "5", "10"),
    "c": ("2", "3", "5", "11"),
    "d": ("2", "3", "5", "12", "14"),
}
# thermal efficiency with the states of Table 5, the efficiencies of Table 2
# and Eq. (1)
EFFICIENCY_FROM_STATES = {"a": 37.87, "b": 38.34, "c": 40.74, "d": 42.61}
DEVIATIONS = {
    "c": {
        "2": (
            "Table 5 prints 123.23 degC for the same compressor (same inlet state, outlet pressure and efficiency) "
            "in cycles (a) and (b)"
        ),
        "3": (
            "The energy balance of the recuperator E-2b with the other states of Table 5 gives 433.51 degC, with the "
            "turbine outlet temperature of cycles (a) and (d) (state 5) it gives the value of TESPy"
        ),
        "5": (
            "Table 5 prints 457.14 degC for the same turbine (same inlet state, outlet pressure and efficiency) in "
            "cycles (a) and (d)"
        ),
        "11": (
            "The recompressor with the printed inlet of 128.26 degC and 85 % isentropic efficiency gives 264.17 degC"
        ),
    },
    "d": {
        "3": (
            "The energy balance of the recuperator E-2b with the other states of Table 5 gives 386.65 degC"
        ),
    },
}

# half of the last printed digit
TOLERANCES = pd.DataFrame(
    [("T", 0.005, 0.0), ("eta_th", 0.005, 0.0)], columns=["quantity", "atol", "rtol"]
).set_index("quantity")

NOTES = [
    "The exergy values of Tables 5 and 6 are not compared.",
    "Table 2 prints the turbine inlet pressure as 250 degC, which is read as 250 bar as in Table 5.",
    "The minimum temperature difference of the recuperators of 5 K is applied at their cold end, as in the states of "
    "Table 5.",
]


def reference(cycle):
    """Reference table of one cycle.

    Parameters
    ----------
    cycle : str
        "a", "b", "c" or "d", see Fig. 1 of the paper.

    Returns
    -------
    pandas.DataFrame
    """
    deviations = DEVIATIONS.get(cycle, {})
    rows = [
        (
            "streams", name, "T", STATES[cycle][name][0], "degC", f"Table 5 ({cycle}), p. 9",
            deviations.get(name, ""), "connection",
        ) for name in COMPARED[cycle]
    ]
    rows.append((
        "performance", "cycle", "eta_th", EFFICIENCY[cycle], "%", f"Table 4 ({cycle}), p. 8",
        f"The states of Table 5 and the efficiencies of Table 2 give {EFFICIENCY_FROM_STATES[cycle]} % with Eq. (1)",
        "network",
    ))
    columns = INDEX + ["value", "unit_of_measure", "source", "note", "kind"]
    return pd.DataFrame(rows, columns=columns).set_index(INDEX)

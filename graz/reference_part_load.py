"""Reference of the Graz Cycle part load benchmark: Mitterrutzner, Sanz and
Nord (2022), control strategy S3 (Table 4)."""
import pandas as pd

SOURCE = (
    "B. Mitterrutzner, W. Sanz, L. O. Nord (2022), A part-load analysis and "
    "control strategies for the Graz Cycle, International Journal of "
    "Greenhouse Gas Control 113, 103521, doi:10.1016/j.ijggc.2021.103521"
)
INDEX = ["table", "item", "quantity"]
LOADS = [100, 90, 80, 70, 60, 50, 40]

# oxygen generation and compression in MJ/kg (p. 5)
OXYGEN_WORK = 1.082

# Table 4, column "This study", quantity: (unit, values per load)
S3 = {
    "eta_thermal": ("%", [66.3, 65.8, 64.9, 63.7, 62.2, 60.2, 57.7]),
    "eta_el": ("%", [64.4, 63.9, 63.1, 62.0, 60.5, 58.5, 56.0]),
    "eta_oxygen": ("%", [55.1, 54.6, 53.8, 52.6, 51.1, 49.2, 46.7]),
    "eta_net": ("%", [53.1, 52.6, 51.8, 50.6, 49.1, 47.2, 44.7]),
    "P_HTT": ("MW", [95.49, 86.94, 78.76, 70.77, 62.90, 55.04, 47.13]),
    "P_turbines": ("MW", [113.53, 103.13, 93.21, 83.58, 74.12, 64.70, 55.26]),
    "P_compression": ("MW", [37.12, 34.35, 32.07, 30.06, 28.22, 26.43, 24.61]),
    "P_el": ("MW", [73.73, 66.36, 58.99, 51.61, 44.25, 36.87, 29.49]),
    "P_oxygen": ("MW", [10.64, 9.67, 8.72, 7.78, 6.85, 5.91, 4.98]),
    "P_co2": ("MW", [2.19, 1.99, 1.80, 1.62, 1.41, 1.34, 1.25]),
    "P_net": ("MW", [60.90, 54.70, 48.47, 42.21, 35.94, 29.62, 23.26]),
    "Q_in": ("MW", [113.75, 103.38, 93.22, 83.20, 73.24, 63.28, 53.27]),
    "w_water_HTT_out": ("%", [75.8, 75.8, 75.9, 76.0, 76.2, 76.5, 77.0]),
    "w_CO2_HTT_out": ("%", [22.0, 22.0, 21.9, 21.8, 21.6, 21.3, 21.0]),
    "T_HTT_in": ("degC", [1400.0] * 7),
    "T_HTT_out": ("degC", [568.7, 566.9, 563.6, 558.8, 552.4, 544.0, 532.8]),
    "p_HTT_in": ("bar", [40.0, 36.4, 32.9, 29.6, 26.2, 22.9, 19.5]),
    "p_HTT_out": ("bar", [1.053, 0.964, 0.879, 0.795, 0.714, 0.632, 0.550]),
    "T_HPT_in": ("degC", [554.1, 547.0, 538.8, 529.3, 517.8, 503.7, 485.6]),
    "p_HPT_in": ("bar", [185.1, 167.7, 151.4, 135.8, 120.6, 105.5, 90.5]),
    "T_LPT_in": ("degC", [203.2, 204.5, 205.7, 207.1, 208.6, 210.8, 213.9]),
    "pr_C1_C2": ("-", [41.2, 41.1, 41.0, 40.8, 40.7, 40.4, 40.1]),
    "T_C1_in": ("degC", [102.2, 100.7, 98.3, 95.3, 91.5, 86.9, 81.2]),
    "dT_HRSG_min": ("K", [5.0, 4.4, 3.9, 3.4, 2.9, 2.4, 2.0]),
    "cooling_ratio": ("%", [13.4, 13.9, 14.7, 15.9, 17.3, 19.3, 22.0]),
    "recycle_ratio": ("%", [53.7, 53.9, 54.3, 54.7, 55.2, 55.8, 56.6]),
    "m_fuel": ("kg/s", [2.45, 2.22, 2.01, 1.79, 1.58, 1.36, 1.15]),
    "m_oxygen": ("kg/s", [10.07, 9.15, 8.25, 7.36, 6.48, 5.60, 4.71]),
    "m_CO2_out": ("kg/s", [7.30, 6.64, 6.00, 5.40, 4.87, 4.45, 4.16]),
    "m_C1": ("kg/s", [34.72, 31.90, 29.26, 26.71, 24.21, 21.72, 19.22]),
}

# Compared quantities with half of the last printed digit. Not compared are
# inputs of the model and quantities that follow from the others with
# constant factors (efficiencies, electrical power, CO2 compression power,
# pressure ratio, recycle ratio).
TOLERANCES = pd.DataFrame([
    ("P_HTT", 0.005, 0.0), ("P_turbines", 0.005, 0.0), ("P_compression", 0.005, 0.0), ("P_oxygen", 0.005, 0.0),
    ("P_net", 0.005, 0.0), ("w_water_HTT_out", 0.05, 0.0), ("w_CO2_HTT_out", 0.05, 0.0), ("T_HTT_out", 0.05, 0.0),
    ("p_HTT_in", 0.05, 0.0), ("p_HTT_out", 0.0005, 0.0), ("T_HPT_in", 0.05, 0.0), ("p_HPT_in", 0.05, 0.0),
    ("T_LPT_in", 0.05, 0.0), ("T_C1_in", 0.05, 0.0), ("dT_HRSG_min", 0.05, 0.0), ("m_oxygen", 0.005, 0.0),
    ("m_CO2_out", 0.005, 0.0), ("m_C1", 0.005, 0.0),
], columns=["quantity", "atol", "rtol"]).set_index("quantity")
# inputs at full load, or fitted (exhaust temperature)
FULL_LOAD_INPUTS = {"T_HTT_out", "p_HTT_in", "p_HTT_out", "p_HPT_in", "T_LPT_in", "dT_HRSG_min"}

FEED_WATER_NOTE = (
    "The feed water, which cools this stream, gets colder with the falling pressure of the deaerator. The paper does "
    "not print its deaerator pressure and preheater temperatures. The model keeps the relative pressure loss of the "
    "bleed and the subcooling of the preheated water of the design"
)
COOLED_TURBINE_NOTE = (
    "The cooled turbine model of the paper is not published. With a lower efficiency of the high temperature turbine "
    "in TESPy (0.6 points at 70 %, 1.4 points at 40 % load), this temperature agrees within 3 K"
)

CO2_NOTE = (
    "Simplification of the TESPy model: the cooler behind the last CO2 compressor is missing, so more water stays in "
    "the CO2. Cooled to 30 degC, the CO2 flow of TESPy would be 7.31 kg/s"
)

ABBREVIATIONS = (
    "Abbreviations: high temperature turbine (HTT), high pressure turbine (HPT), low pressure turbine (LPT), first "
    "recycle compressor (C1), heat recovery steam generator (HRSG)."
)
PLANT_NOTES = [
    ABBREVIATIONS,
    "Table 4 labels the composition of the working fluid as mol%. This might be a misprint, because the values fit to "
    "mass fractions. They are compared as mass fractions.",
    "The cooler behind the last CO2 compressor and the return of separated water, which the paper adds to the plant of "
    "Sanz et al. (2005), are not modelled.",
    "The efficiencies of Table 4 are not compared, because in our calculation they do not fit together with the powers "
    "of the same table. The ratio of net power and heat input is 0.4 percentage points above the "
    "printed net efficiency at full load, equal at about 60 % load and 1.0 points below it at 40 % load.",
]
DESIGN_NOTES = PLANT_NOTES + [
    "The paper gives no efficiency for the sections of the cooled high temperature turbine. The 90.3 % per section of "
    "the model are fitted to the printed exhaust temperature of 568.7 degC, which is therefore not compared.",
    "The cause of the deviations without a note in the tables is unknown. The mass flow of the compressor C1 is "
    "2.6 % and the powers are up to 2.9 % higher than in the paper, the net power is equal within 0.1 %.",
]
PART_LOAD_NOTES = PLANT_NOTES + [
    "The cooling steam ratio per load is an input from Table 4, because the paper does not publish its model of the "
    "cooled turbine. In TESPy the turbine sections keep their design efficiency.",
    "The paper reduces the efficiency of steam turbines for wet steam at the outlet (Eq. 5), TESPy does not.",
    "The pressures of the bleed, the preheater and the deaerator follow the pressure behind the heat recovery steam "
    "generator. The paper does not describe them at part load. The gas of the bleed leaves the preheater below 1 bar "
    "(0.51 bar at 40 % load), its compression to the 1 bar of the CO2 outlet is not modelled (less than 0.1 % of the "
    "net power).",
    "The cause of the deviations without a note in the tables is unknown. They grow towards low load: the net power is "
    "0.5 % too high at 90 % load and 6.0 % at 40 % load.",
]


def oxygen_note(load):
    """The printed mass flow and power of the oxygen supply of a load do not
    fit together."""
    i = LOADS.index(load)
    m, P = S3["m_oxygen"][1][i], S3["P_oxygen"][1][i]
    return (
        f"These values do not fit together in our calculation: {m:.2f} kg/s need {m * OXYGEN_WORK:.2f} MW at "
        f"1082 kJ/kg, Table 4 prints {P:.2f} MW, which are {P / OXYGEN_WORK:.2f} kg/s"
    )


def reference(loads):
    """Reference table of the given loads in %."""
    rows = []
    for load in loads:
        for quantity in TOLERANCES.index:
            if load == 100 and quantity in FULL_LOAD_INPUTS:
                continue
            unit, values = S3[quantity]
            note = ""
            if quantity == "m_oxygen":
                note = oxygen_note(load)
            elif load == 100 and quantity == "m_CO2_out":
                note = CO2_NOTE
            elif load < 100 and quantity == "T_C1_in":
                note = FEED_WATER_NOTE
            elif load < 100 and quantity in ("T_HTT_out", "T_HPT_in", "T_LPT_in"):
                note = COOLED_TURBINE_NOTE
            rows.append(("part_load", f"load {load}", quantity, values[LOADS.index(load)], unit, "Table 4", note))
    ref = pd.DataFrame(rows, columns=INDEX + ["value", "unit_of_measure", "source", "note"])
    return ref.set_index(INDEX)

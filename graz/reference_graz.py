"""Reference of the Graz Cycle benchmark: Sanz et al. (2005), design with
the modified component efficiencies and losses (Table 1, Table 2, Fig. 8)."""
import pandas as pd

SOURCE = (
    "W. Sanz, H. Jericha, F. Luckel, E. Goettlich, F. Heitmeir (2005), A "
    "further step towards a Graz Cycle power plant for CO2 capture, ASME "
    "Turbo Expo 2005, GT2005-68456"
)
INDEX = ["table", "item", "quantity"]

# Causes of deviations, the numbers are the values of Fig. 8 evaluated with
# the property data of the model
COMBUSTOR_NOTE = (
    "The energy balance of the combustor with the streams of Fig. 8 has a gap of 1.3 MW (0.9 % of the heat input)"
)
OXYGEN_NOTE = "With the fuel of Fig. 8, the printed flow is an oxygen excess of 2.7 %. Table 1 states 3 %"
CARBON_NOTE = (
    "The carbon balance of Fig. 8 does not close in our calculation: the gas to the low pressure turbine and "
    "the bleed carries 8.20 kg/s CO2, the fuel gives 8.16 kg/s"
)
PIPE_NOTE = (
    "Throttling from 185.1 to 180.1 bar cools the steam from 554.0 to 552.1 degC. The 549.0 degC of Fig. 8 include a "
    "heat loss that the paper does not state"
)
COOLING_TURBINE_NOTE = (
    "The paper does not print the efficiency of the cooling steam turbine, the model assumes 90 %. The states of "
    "Fig. 8 give 92 %. The inlet is 3 K hotter, see HPT in"
)
POWER_NOTE = "Follows from the outlet temperatures of the compressors, the states of Fig. 8 give 46.9 MW with the pumps"


def compressor_note(states, table):
    return f"The states of Fig. 8 give an isentropic efficiency of {states} %, Table 1 states {table} %"


# Fig. 8: compared temperatures in degC and mass flows in kg/s with half of
# the last printed digit. Inputs of the model, pressures and values that
# repeat along a branch are left out.
STREAMS = [
    # gas loop
    ("oxygen", "m", 11.55, 0.005, OXYGEN_NOTE),
    ("combustor out", "m", 72.23, 0.005, COMBUSTOR_NOTE),
    ("HTT1 out", "T", 1092.0, 0.5, ""),
    ("HTT2 out", "T", 750.4, 0.05, ""),
    ("superheater gas out", "T", 451.8, 0.05, ""),
    ("C1 in", "T", 96.74, 0.005, ""),
    ("C1 in", "m", 45.29, 0.005, COMBUSTOR_NOTE),
    ("C1 out", "T", 425.2, 0.05, compressor_note(91, 88)),
    ("C2 out", "T", 599.0, 0.05, compressor_note(90, 88)),
    # low pressure part
    ("LPT in", "m", 33.93, 0.005, ""),
    ("LPT out", "T", 27.43, 0.005, ""),
    ("C3 in", "m", 10.98, 0.005, ""),
    ("C3 out", "T", 178.6, 0.05, compressor_note(91, 78)),
    ("CO2 separator water", "m", 2.745, 0.0005, ""),
    ("C4 out", "T", 137.3, 0.05, compressor_note(95, 78)),
    ("CO2 out", "m", 8.913, 0.0005, ""),
    ("bleed", "m", 2.91, 0.005, ""),
    ("bleed gas", "m", 0.678, 0.0005, ""),
    # water and steam
    ("water out", "m", 2.991, 0.0005, ""),
    ("feed pump in", "T", 87.4, 0.05, ""),
    ("feed pump out", "T", 91.0, 0.05, ""),
    ("economizer 1 out", "T", 191.5, 0.05, ""),
    ("economizer 2 out", "T", 368.5, 0.05, ""),
    ("intercooler steam out", "T", 366.7, 0.05, ""),
    ("HPT in", "T", 549.0, 0.05, PIPE_NOTE),
    ("HPT in", "m", 22.2, 0.05, ""),
    ("HPT out", "T", 329.9, 0.05, "Follows from the inlet temperature of the high pressure turbine, see HPT in"),
    ("combustor steam", "m", 12.31, 0.005, ""),
    ("HTT2 cooling", "T", 210.1, 0.05, COOLING_TURBINE_NOTE),
]
# Fig. 8, mass fractions in %
COMPOSITION = [
    ("combustor out", "w_CO2", 25.29, 0.005, CARBON_NOTE),
    ("combustor out", "w_water", 74.05, 0.005, CARBON_NOTE),
    ("HTT3 out", "w_CO2", 22.25, 0.005, CARBON_NOTE),
    ("HTT3 out", "w_water", 77.14, 0.005, CARBON_NOTE),
]
# Table 2, column of the new assumptions. The other powers and efficiencies
# follow from these with constant factors.
POWER = [
    ("plant", "P_HTT", 119.4, 0.05, ""),
    ("plant", "P_turbines", 142.4, 0.05, ""),
    ("plant", "P_compression", 47.1, 0.05, POWER_NOTE),
    ("plant", "eta_net", 52.6, 0.05, ""),
]
UNITS = {
    "T": "degC", "m": "kg/s", "w_CO2": "%", "w_water": "%", "P_HTT": "MW", "P_turbines": "MW", "P_compression": "MW",
    "eta_net": "%",
}
# the rounding is given per value in the reference table
TOLERANCES = pd.DataFrame({"atol": 0.0, "rtol": 0.0}, index=pd.Index(list(UNITS), name="quantity"))

NOTES = [
    "Streams and components: high temperature turbine (HTT) with the sections 1 to 3, high pressure turbine (HPT), low "
    "pressure turbine (LPT), compressors C1 and C2 of the recycled gas and C3 and C4 of the CO2.",
    "The working fluid is modelled as an ideal mixture of real fluids. The paper uses the water and steam properties "
    "of IAPWS-IF97 and an own correlation for CO2.",
    "The paper gives an isentropic efficiency of 90.3 % for the whole high temperature turbine including the cooling "
    "losses. The model has three uncooled sections with mixing of the cooling steam in between. Their efficiency of "
    "89 % is fitted to the printed exhaust temperature of 579.3 degC, which is therefore not compared.",
    "The cause of the deviations without a note in the tables is unknown. They are below 2 % of the printed value, "
    "apart from the water that leaves the cycle (4 %), which is the small difference of two large flows.",
]


def reference():
    """Reference table of the design."""
    rows = [("stream", *row[:3], UNITS[row[1]], "Fig. 8", *row[3:]) for row in STREAMS]
    rows += [("composition", *row[:3], UNITS[row[1]], "Fig. 8", *row[3:]) for row in COMPOSITION]
    rows += [("power", *row[:3], UNITS[row[1]], "Table 2", *row[3:]) for row in POWER]
    ref = pd.DataFrame(rows, columns=INDEX + ["value", "unit_of_measure", "source", "atol", "note"])
    return ref.set_index(INDEX)

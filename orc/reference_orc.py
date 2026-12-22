"""Reference of the ORC benchmark: Dickes et al. (2017), test rig ORC1.

:code:`DATA` holds the 45 measured points of Table A.6. They are the
boundary conditions of the model and the data its component laws are fitted
to, not the reference. The reference are the results of the paper's own
models: the thermal efficiency per point (Fig. 12a) and the temperatures of
the cycle at one point (Fig. 10).
"""
import pandas as pd

SOURCE = (
    "R. Dickes, O. Dumont, R. Daccord, S. Quoilin, V. Lemort (2017), Modelling "
    "of organic Rankine cycle power systems in off-design conditions: An "
    "experimentally-validated comparative study, Energy 123, 710-727, "
    "doi:10.1016/j.energy.2017.01.130"
)
INDEX = ["table", "model", "item", "quantity"]

# Table A.6, measured points of ORC1. Names of the paper: wf = working fluid, htf_h = thermal oil, htf_c = air,
# pp = pump, ev = evaporator, exp = expander, cd = condenser, su = supply, ex = exhaust.
# mass flow: working fluid in g/s, thermal oil and air in kg/s; pressure in bar
FLOWS_AND_PRESSURES = pd.DataFrame([
    ( 1, 34.94, 0.96, 1.45, 1.62,  8.67,  8.39, 1.76),
    ( 2, 27.82, 0.93, 1.45, 1.59, 10.24,  9.98, 1.67),
    ( 3, 27.82, 0.94, 0.51, 2.05, 10.59, 10.37, 2.06),
    ( 4, 26.86, 0.92, 0.22, 3.18, 10.74, 10.57, 3.18),
    ( 5,  26.3, 0.92, 0.11, 5.12, 11.11, 10.99, 5.12),
    ( 6, 27.46, 0.94, 0.37,  2.4, 10.72,  10.6,  2.4),
    ( 7, 59.95, 0.94, 1.44, 1.76, 11.15, 10.66,  2.3),
    ( 8, 59.87, 0.98, 0.78, 2.22, 11.09, 10.66, 2.65),
    ( 9, 50.43, 0.95, 0.48, 2.81, 10.32,  9.96, 3.02),
    (10,  44.8, 0.95, 0.17, 5.98, 11.31, 11.02, 6.02),
    (11, 65.84, 0.94, 1.43, 2.01, 13.79, 13.18, 2.61),
    (12, 65.93, 0.94, 1.42, 2.03, 13.44, 12.84, 2.63),
    (13, 65.94, 0.94, 1.42, 2.05, 12.95, 12.41, 2.65),
    (14, 65.76, 0.95, 0.86, 2.54, 13.04, 12.49, 3.03),
    (15, 67.99, 0.94, 0.55, 3.43,  13.7,  13.1, 3.83),
    (16, 66.99, 0.95, 0.37, 4.73, 13.69, 13.12, 5.01),
    (17, 65.42, 0.94, 0.26, 6.63, 13.98, 13.53, 6.82),
    (18, 67.34, 0.95, 0.43, 4.33, 12.99, 12.42, 4.62),
    (19, 67.68, 0.96, 0.52, 3.65, 13.04, 12.45, 4.06),
    (20, 68.37, 0.96, 0.71, 2.92, 13.03, 12.41, 3.41),
    (21, 55.72, 0.95, 0.69, 2.69,  13.3, 12.83,  3.0),
    (22, 55.68, 0.95, 0.52, 3.23,  12.9, 12.46, 3.49),
    (23, 55.11, 0.95, 0.38, 4.01, 13.19, 12.77, 4.21),
    (24, 53.41, 0.97, 0.26, 5.49, 14.31,  14.1,  5.6),
    (25, 44.78, 0.93, 0.29, 4.24, 13.44, 13.14, 4.34),
    (26, 45.38, 0.94, 0.45, 3.18, 13.49,  13.2, 3.33),
    (27, 45.92, 0.94, 0.59, 2.69,  13.3, 12.98, 2.89),
    (28, 46.16, 0.95, 1.43,  1.9, 13.48, 13.01, 2.21),
    (29, 36.88, 0.92, 0.75,  2.1,  7.51,  7.12, 2.25),
    (30, 38.27, 0.95, 0.41, 2.91,  7.92,  7.62, 2.99),
    (31, 37.59, 0.94, 0.26, 3.87,  8.48,  8.19, 3.92),
    (32, 34.04, 0.92, 0.18, 4.78,  8.67,  8.45, 4.78),
    (33, 27.04, 0.94, 0.11, 5.66,  8.58,  8.41, 5.66),
    (34, 18.69, 0.93,  0.1, 4.45,  6.58,  6.51, 4.45),
    (35,  18.3, 0.93,  0.1, 4.26,   7.9,  7.79, 4.26),
    (36, 15.22, 0.93, 0.15,  3.1,  6.89,  6.85,  3.1),
    (37, 15.28, 0.93, 0.22, 2.52,   6.9,  6.82, 2.52),
    (38, 15.31, 0.95, 0.38, 2.05,  6.72,  6.63, 2.05),
    (39, 15.24, 0.93, 1.15, 1.65,  6.47,  6.35, 1.66),
    (40,  32.0, 0.95, 1.44, 1.77,  7.14,  6.81, 1.85),
    (41,  32.1, 0.96, 1.44, 1.76,  6.81,  6.46, 1.85),
    (42, 31.92, 0.96, 1.44, 1.73,  7.53,  7.33, 1.83),
    (43, 32.06, 0.95, 0.68, 2.06,  7.17,  6.92, 2.12),
    (44,  31.8, 0.96, 0.59,  2.2,  7.66,  7.39, 2.21),
    (45, 25.23, 0.95, 0.32, 2.67,  7.19,  7.01, 2.67),
], columns=["point", "m_wf", "m_htf_h", "m_htf_c", "p_pp_su", "p_pp_ex", "p_exp_su", "p_exp_ex"]).set_index("point")

# temperature in degC, power in W, speed in 1/min
TEMPERATURES_AND_POWERS = pd.DataFrame([
    ( 1, 17.9, 19.2, 38.2,  96.6,  91.0, 59.7, 32.9,  97.3,  93.4, 17.6, 22.6,  70.0,  652.0, 240.0, 3680.0),
    ( 2, 18.1, 19.6, 37.2, 105.4,  96.5, 64.0, 39.5, 106.3, 102.9, 18.1, 22.2,  63.0,  475.0, 200.0, 1890.0),
    ( 3, 21.7, 22.5, 41.5, 104.8,  96.5, 66.0, 39.4, 105.7, 102.5, 18.8, 30.0,  67.0,  420.0, 200.0, 1700.0),
    ( 4, 32.7, 31.0, 50.2, 104.6,  96.3, 69.2, 47.4, 105.4, 102.4, 20.2, 43.3,  65.0,  359.0, 200.0, 1620.0),
    ( 5, 48.0, 43.3, 60.2, 105.5,  96.3, 75.5, 63.6, 106.4, 103.6, 21.3, 61.9,  56.0,  255.0, 200.0, 1554.0),
    ( 6, 24.8, 25.1, 44.1, 104.0,  96.0, 66.0, 39.6, 104.8, 101.7, 19.5, 34.3,  70.0,  399.0, 200.0, 1640.0),
    ( 7, 19.1, 20.4, 46.9, 102.5,  99.1, 67.0, 37.4, 106.4,  99.8, 18.3, 26.6, 130.0, 1041.0, 400.0, 7680.0),
    ( 8, 22.9, 23.8, 49.8,  99.7,  96.5, 66.2, 41.7, 106.4, 100.2, 18.8, 33.8, 128.0,  939.0, 400.0, 7300.0),
    ( 9, 26.9, 27.2, 54.6, 104.1,  99.9, 73.7, 45.8, 105.0,  99.7, 19.4, 39.6, 104.0,  725.0, 340.0, 6320.0),
    (10, 50.8, 47.9, 71.8, 104.2,  97.5, 82.5, 69.5, 106.2, 102.1, 22.8, 66.8,  82.0,  263.0, 320.0, 3780.0),
    (11, 22.3, 23.6, 50.8, 114.0, 111.4, 73.3, 41.3, 115.5, 108.3, 20.9, 30.2, 150.0, 1405.0, 440.0, 5660.0),
    (12, 22.8, 24.0, 52.1, 115.1, 112.5, 75.5, 41.5, 116.1, 108.8, 21.3, 30.6, 147.0, 1399.0, 440.0, 6280.0),
    (13, 22.9, 24.2, 53.6, 116.5, 113.8, 78.1, 41.8, 117.2, 109.9, 21.4, 30.8, 146.0, 1389.0, 440.0, 7100.0),
    (14, 26.1, 27.1, 57.2, 115.3, 112.9, 79.1, 45.9, 116.0, 109.1, 22.5, 37.5, 142.0, 1283.0, 440.0, 6822.0),
    (15, 32.4, 32.9, 61.3, 111.7, 109.2, 77.4, 53.5, 115.7, 108.8, 23.4, 46.5, 148.0, 1153.0, 460.0, 6334.0),
    (16, 40.3, 40.0, 70.6, 114.3, 110.8, 86.9, 62.8, 116.4, 110.0, 24.6, 56.7, 137.0,  751.0, 460.0, 6340.0),
    (17, 51.6, 50.2, 79.3, 112.6, 108.2, 92.4, 74.3, 116.8, 111.0, 25.6, 68.4, 125.0,  291.0, 460.0, 5640.0),
    (18, 36.8, 36.8, 71.4, 117.9, 113.8, 93.9, 60.0, 118.7, 112.2, 24.2, 53.6, 135.0,  554.0, 460.0, 7960.0),
    (19, 33.4, 33.8, 67.1, 117.4, 114.0, 89.1, 55.5, 118.2, 111.5, 23.8, 48.7, 141.0,  849.0, 460.0, 7820.0),
    (20, 29.3, 30.0, 61.7, 116.0, 113.3, 83.7, 49.7, 117.0, 110.1, 23.4, 42.0, 147.0, 1107.0, 460.0, 7920.0),
    (21, 27.9, 28.8, 56.6, 116.4, 113.1, 78.1, 45.5, 117.3, 111.4, 23.3, 39.1, 129.0, 1112.0, 380.0, 4380.0),
    (22, 31.1, 31.6, 60.2, 115.7, 112.5, 80.3, 50.4, 116.6, 110.8, 23.6, 44.2, 125.0, 1039.0, 380.0, 4800.0),
    (23, 36.8, 36.5, 65.1, 115.9, 112.0, 82.9, 56.7, 116.8, 111.3, 23.9, 50.8, 121.0,  883.0, 380.0, 4420.0),
    (24, 47.3, 46.0, 72.1, 115.8, 111.6, 85.7, 66.9, 118.3, 113.3, 25.5, 61.7, 113.0,  660.0, 380.0, 3100.0),
    (25, 40.3, 39.7, 64.4, 117.4, 112.3, 82.4, 57.8, 118.3, 113.7, 24.8, 53.0, 102.0,  730.0, 320.0, 2960.0),
    (26, 33.0, 33.2, 58.1, 116.9, 112.6, 78.5, 48.9, 117.9, 113.1, 23.8, 43.4, 109.0,  852.0, 320.0, 2980.0),
    (27, 29.4, 30.0, 54.6, 116.1, 112.0, 76.2, 44.3, 117.1, 112.1, 23.4, 38.7, 111.0,  917.0, 320.0, 3090.0),
    (28, 23.6, 24.9, 47.4, 114.4, 109.8, 71.8, 40.3, 115.6, 110.5, 22.2, 28.8, 108.0,  944.0, 320.0, 2960.0),
    (29, 22.9, 23.8, 45.2,  94.6,  88.4, 67.2, 37.4,  95.3,  91.1, 21.1, 31.0,  70.0,  446.0, 250.0, 6900.0),
    (30, 29.1, 28.9, 51.5,  92.8,  87.0, 69.0, 45.4,  93.4,  89.4, 22.0, 40.2,  70.0,  352.0, 260.0, 6140.0),
    (31, 37.8, 36.3, 58.2,  93.5,  87.1, 72.4, 54.3,  94.5,  90.7, 22.7, 49.4,  68.0,  244.0, 260.0, 5060.0),
    (32, 44.7, 42.2, 62.3,  93.8,  86.1, 74.4, 61.1,  95.3,  91.9, 24.1, 56.8,  59.0,  150.0, 240.0, 3940.0),
    (33, 52.1, 47.9, 63.4,  93.9,  84.4, 76.1, 67.3,  94.8,  92.1, 24.4, 65.6,  50.0,   66.0, 200.0, 2620.0),
    (34, 45.1, 41.3, 50.5,  88.8,  77.4, 69.2, 58.7,  89.7,  87.7, 24.1, 57.7,  39.0,   63.0, 140.0, 2240.0),
    (35, 44.4, 40.8, 50.1,  90.1,  79.5, 62.8, 57.2,  91.0,  89.1, 24.3, 56.6,  40.0,  141.0, 140.0, 1400.0),
    (36, 38.4, 36.9, 43.2,  89.9,  79.3, 59.3, 50.6,  90.9,  89.2, 23.4, 42.9,  43.0,  176.0, 120.0, 1380.0),
    (37, 31.5, 30.8, 38.0,  90.4,  79.6, 56.6, 46.6,  91.4,  89.6, 22.7, 36.3,  46.0,  204.0, 120.0, 1360.0),
    (38, 25.9, 26.3, 34.1,  90.5,  79.4, 54.8, 44.0,  91.4,  89.6, 21.9, 30.1,  45.0,  216.0, 120.0, 1440.0),
    (39, 23.5, 24.5, 31.4,  90.1,  79.2, 52.4, 42.7,  91.2,  89.3, 21.2, 23.9,  44.0,  246.0, 120.0, 1500.0),
    (40, 21.3, 22.5, 38.7,  91.2,  85.4, 58.6, 35.7,  91.9,  88.3, 21.0, 25.5,  57.0,  540.0, 220.0, 5300.0),
    (41, 21.4, 22.5, 39.2,  90.3,  84.5, 60.3, 36.7,  91.0,  87.4, 20.9, 25.5,  57.0,  481.0, 220.0, 6060.0),
    (42, 21.4, 22.6, 37.4,  87.9,  82.6, 53.7, 32.7,  89.7,  86.1, 20.9, 25.4,  60.0,  554.0, 220.0, 4020.0),
    (43, 23.3, 24.2, 41.0,  87.7,  82.3, 57.5, 35.0,  88.5,  84.9, 21.6, 31.1,  61.0,  479.0, 220.0, 4960.0),
    (44, 24.9, 25.5, 40.7,  82.8,  77.4, 51.7, 36.2,  88.0,  84.5, 21.7, 32.1,  62.0,  452.0, 220.0, 3540.0),
    (45, 30.2, 29.5, 44.1,  88.3,  81.2, 58.9, 41.9,  89.1,  86.3, 22.5, 37.6,  50.0,  331.0, 180.0, 2940.0),
], columns=["point", "T_pp_su", "T_pp_ex", "T_ev_su", "T_ev_ex", "T_exp_su", "T_exp_ex", "T_cd_su",
    "T_htf_h_su", "T_htf_h_ex", "T_htf_c_su", "T_htf_c_ex", "W_pp", "W_exp", "N_pp", "N_exp"]).set_index("point")

DATA = FLOWS_AND_PRESSURES.join(TEMPERATURES_AND_POWERS)

# Fig. 12a, thermal efficiency (W_exp - W_pp) / Q_ev in %, read from the vector graphics with
# paper_sources/digitize_fig10_fig12.py: measured and result of the two model families. 13 markers lie closer than
# 0.035 % to a neighbour and cannot be assigned to a point, they are left out.
FIG12A = pd.DataFrame([
    ( 1, 7.2451, 6.2806, 7.2089),
    ( 2, 6.2152, 7.4831, 5.4158),
    ( 3, 5.4908, 6.9979, 6.4283),
    ( 4, 5.0058, 5.9431, 6.0275),
    ( 5, 3.6903, 3.8335, 2.6099),
    ( 8, 6.3704, 4.8671, 6.4915),
    (10, 2.1663, 2.6099,  1.766),
    (11, 8.5479, 6.0486, 9.5715),
    (12, 8.5044, 5.7743, 9.1918),
    (13, 8.4192, 5.3946, 8.5801),
    (14, 7.9869, 5.0148,  7.441),
    (15, 7.1879, 4.8671, 6.1962),
    (16, 4.6843, 3.7703, 4.4454),
    (18, 3.1061, 3.5382, 2.7787),
    (19, 5.0829, 4.0444,  3.939),
    (20, 6.6297, 4.4031, 5.3314),
    (21, 8.0584, 5.9642, 8.1793),
    (22, 7.6781, 5.3946, 6.7447),
    (26, 7.5427, 6.4283, 7.6941),
    (29, 4.6253, 3.4538, 4.7195),
    (30, 3.5262, 3.3694, 3.3904),
    (31, 2.3494, 3.2639, 2.9475),
    (33, 0.3079, 2.2512, 0.7956),
    (34, 0.6156, 2.6099, 0.7956),
    (35, 2.6542, 3.5382, 1.7239),
    (36, 3.9867, 5.0782, 3.6015),
    (37,   4.56, 5.9219, 4.9094),
    (38,  4.805, 6.1962, 5.5211),
    (39, 5.6141, 6.7447, 6.4706),
    (41, 5.8652, 4.0023, 5.6478),
    (43, 5.9473, 4.2343, 5.2258),
    (45, 5.1652, 5.0782, 4.5296),
], columns=["point", "measured", "CstEff", "PolEff"]).set_index("point")

# Fig. 10, left panel: temperatures in degC at point 26 of Table A.6. The caption says #32, but only the measurements
# of point 26 match the measured markers.
FIG10_POINT = 26
FIG10 = pd.DataFrame([
    ("CstEff", 56.04, 116.61, 111.75, 79.76, 49.93),
    ("PolEff", 60.53, 116.97, 112.12, 80.30, 49.21),
], columns=["model", "ev_su", "ev_ex", "exp_su", "exp_ex", "cd_su"]).set_index("model")

# deviations with their cause by model and state of Fig. 10
EXHAUST_NOTE = (
    "The paper does not print the fitted efficiency and heat loss of the expander. Its model exhausts {paper} K warmer "
    "than measured (78.5 degC), the model fitted here {tespy} K colder."
)
DEVIATIONS = {
    ("CstEff", "exp_ex"): EXHAUST_NOTE.format(paper=1.3, tespy=1.4),
    ("CstEff", "cd_su"): (
        "Follows from the expander exhaust temperature, which is 2.7 K lower than in the paper's model and enters "
        "the recuperator in front of this state."
    ),
    ("PolEff", "exp_ex"): EXHAUST_NOTE.format(paper=1.8, tespy=0.5),
}

# Reading accuracy of the vector graphics: 0.01 % and 0.05 K. The model tolerances cover the parameters the paper
# does not print. Their effect was estimated by fitting the laws to the relative instead of the absolute errors.
REASON_CSTEFF = (
    "The paper does not print its constant efficiencies, here they are the mean values of the 45 points. Minimising "
    "the mean relative error instead changes the thermal efficiency by 17 % and the temperatures by 0.6 to 5 K."
)
REASON_POLEFF = (
    "The paper does not print its polynomial coefficients, here they are fitted with least squares. Fitting the "
    "relative errors instead changes the thermal efficiency by 2 % (median) to 27 % and the temperatures by up to "
    "1.6 K, depending on the norm."
)
TOLERANCE_COLUMNS = ["quantity", "atol", "rtol", "model_atol", "model_rtol", "reason"]
TOLERANCES = {
    "CstEff": pd.DataFrame([
        ("eta_th", 0.01, 0.0, 0.0, 0.055, REASON_CSTEFF),
        ("T", 0.05, 0.0, 1.5, 0.0, REASON_CSTEFF),
    ], columns=TOLERANCE_COLUMNS).set_index("quantity"),
    "PolEff": pd.DataFrame([
        ("eta_th", 0.01, 0.0, 0.0, 0.09, REASON_POLEFF),
        ("T", 0.05, 0.0, 1.5, 0.0, REASON_POLEFF),
    ], columns=TOLERANCE_COLUMNS).set_index("quantity"),
}

FIGURE_NOTES = [
    "Figures 10 and 12a of the paper are vector graphics. Their markers are read to about 0.01 % (efficiency) and "
    "0.05 K (temperature).",
    "In Fig. 12a, 13 of the 45 markers lie too close to a neighbour to be assigned to a measured point. The remaining "
    "32 points are compared.",
    "The left panel of Fig. 10 fits to point 26 of Table A.6. The point 32 in its caption might be a misprint. The "
    "right panel matches no point of the table and is not used.",
]
NOTES = {
    "CstEff": [
        "Constant efficiency models (CstEff): the isentropic and volumetric efficiencies of pump and expander and the "
        "thermal efficiencies of the heat exchangers are constants. The paper does not print them, so they are the "
        "mean values of the 45 measured points here.",
        *FIGURE_NOTES,
    ],
    "PolEff": [
        "Polynomial models (PolEff): the efficiencies are second order polynomials of the operating conditions. The "
        "paper does not print the coefficients, so they are fitted to the 45 measured points here.",
        "The polynomials have all terms up to a total degree of two. Eq. 2 of the paper also contains the products of "
        "higher degree, but only the shorter form reproduces the fitting errors of its Table C.8.",
        *FIGURE_NOTES,
    ],
}


def reference(model):
    """Model results of the paper for one model family: thermal efficiency
    per point (Fig. 12a) and cycle temperatures of one point (Fig. 10)."""
    points = pd.DataFrame({
        "table": "efficiency", "model": model, "item": [f"point {n}" for n in FIG12A.index],
        "quantity": "eta_th", "value": FIG12A[model].values, "unit_of_measure": "%",
        "source": "Fig. 12a",
    })
    states = pd.DataFrame({
        "table": "state", "model": model, "item": FIG10.columns, "quantity": "T",
        "value": FIG10.loc[model].values, "unit_of_measure": "degC",
        "source": f"Fig. 10 left, point {FIG10_POINT} of Table A.6",
    })
    ref = pd.concat([points, states])
    ref["note"] = [DEVIATIONS.get((model, item), "") for item in ref["item"]]
    return ref.set_index(INDEX).sort_index()

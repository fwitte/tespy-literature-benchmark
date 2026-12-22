"""Fluid property shortcuts of the ammonia heat pump models."""
from CoolProp.CoolProp import PropsSI

NH3 = "NH3"
WATER = "water"


def p_sat(T_degC):
    """Saturation pressure of ammonia in bar."""
    return PropsSI("P", "T", T_degC + 273.15, "Q", 0, NH3) / 1e5


def T_sat(p_bar):
    """Saturation temperature of ammonia in degC."""
    return PropsSI("T", "P", p_bar * 1e5, "Q", 1, NH3) - 273.15


def h_water(T_degC, p_bar):
    """Enthalpy of water in kJ/kg."""
    return PropsSI("H", "T", T_degC + 273.15, "P", p_bar * 1e5, WATER) / 1e3

# Heat pumps with zeotropic mixtures

Heat pump with pure and zeotropic working fluids, which heats water from 40 to
80 °C with four different temperature glides of the heat source. The case
compares the COP and the evaporation and condensation pressure of 24
combinations of working fluid and glide. The properties of the mixtures are
computed with Refprop.

**Source:** {cite:t}`Zuehlsdorf2017`

```{benchmark-cases} zeotropic_heat_pump
```

## Deviations

- **Butane, isobutane, pentane and isopentane**: the paper raises the
  superheating of these fluids to avoid compression into the two-phase region
  but does not print its rule. With the rule of the model the COP is 0.06 to
  0.27 lower for butane, isobutane and pentane and 0.11 higher for isopentane.
- **10 % ethane - 90 % propane**: the condensation pressure is printed as
  35.9 bar. This might be a misprint for 34.9 bar (model: 34.85 bar).
- **Unknown cause**: the two mixtures of dimethyl ether (DME) and isopentane
  (0.13 in the COP, up to 0.7 bar), and seven values that exceed the rounding
  of the paper slightly (up to 0.008 in the COP, 0.0504 bar).

## Flowsheet

```{benchmark-flowsheets} zeotropic_heat_pump
```

(case-heat_pump_zuehlsdorf_fluids)=
## Pure and zeotropic working fluids (Table 2)

```{benchmark-case} zeotropic_heat_pump/heat_pump_zuehlsdorf_fluids
```

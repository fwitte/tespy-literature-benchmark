# Reversed Brayton heat pumps

High-temperature heat pumps with air as the working fluid of a reversed Brayton
cycle: a simple recuperated cycle and a cycle with intercooled compression and
reheated expansion. Both heat air from 100 to 250 °C. The cases compare the
states of the cycles, the powers, heat flows and logarithmic mean temperature
differences of the components and the COP.

**Source:** {cite:t}`Kabat2025`

```{benchmark-cases} brayton_heat_pump
```

## Deviations

- **Pressures, powers and temperatures**: up to 0.8 % in the pressures, 0.3 kW
  in the powers and 0.6 K in the temperatures. The model uses a real gas
  equation of state for air. With air as an ideal gas these values agree
  within 0.008 bar, 0.1 kW and 0.5 K.
- **Heat flows and temperature differences of the intercooled cycle**: up to
  0.1 kW and 0.4 K, caused by the same difference and by the rounded inputs of
  the paper.
- **Unknown cause**: the mass flow of the heat source in both cycles (0.0009
  and 0.0012 kg/s), and in the simple cycle the heat flows of two heat
  exchangers (up to 0.16 kW) and the logarithmic mean temperature differences
  of two heat exchangers (up to 0.55 K).

(case-brayton_kabat_simple)=
## Simple recuperated cycle PA0-R

```{benchmark-flowsheets} brayton_heat_pump simple
```

```{benchmark-case} brayton_heat_pump/brayton_kabat_simple
```

(case-brayton_kabat_intercooled_reheated)=
## Intercooled and reheated cycle PA3-CCTT-R

```{benchmark-flowsheets} brayton_heat_pump intercooled_reheated
```

```{benchmark-case} brayton_heat_pump/brayton_kabat_intercooled_reheated
```

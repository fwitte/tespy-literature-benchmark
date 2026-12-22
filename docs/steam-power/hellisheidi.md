# Geothermal CHP plant Hellisheidi

Double flash plant in Iceland with 303 MW net power and 133 MW of district
heating. Two separators at 10 and 2 bar feed the HP and LP turbines. The
district heating water is heated in a condenser behind the HP turbines and by
the separated brine. Two wet cooling towers cool the condensers. They are
modelled with a component of their own, which exchanges heat and evaporated
water between the cooling water and the ambient air. The results are compared
with the stream table and the powers and heat flows of the supplementary
material.

**Source:** {cite:t}`Manfrida2023`

```{benchmark-cases} hellisheidi
```

## Deviations

- Steam side and net power: up to 0.03 %, because CoolProp gives a slightly
  lower enthalpy of the well fluid than the paper (1644.96 instead of
  1645.2 kJ/kg). With the enthalpy of the paper, the net power agrees within
  1 kW.
- Air flows of the cooling towers: 0.3 to 0.4 % lower, because the enthalpy
  rise of the humid air is 0.36 % higher with CoolProp.
- Blowdowns: 0.5 to 0.6 % lower. They are the small difference between
  condensate and evaporated water, and 0.3 % more water evaporates than in the
  paper.
- Pump 4: 0.15 % lower. The rounding of the printed pressures explains up to
  0.1 %, the cause of the rest is not known.

The second plant of the paper, Nesjavellir, is not rebuilt: in our
calculation, the heat of the condenser and of the district heating exchanger
does not fit together with the water streams that take it up.

## Flowsheet

```{benchmark-flowsheets} hellisheidi
```

(case-hellisheidi_design)=
## Design point of Tables A4 and A6

```{benchmark-case} hellisheidi/hellisheidi_design
```

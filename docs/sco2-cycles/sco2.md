# sCO2 waste heat recovery cycle

Supercritical CO2 cycle that uses the heat of 50 kg/s flue gas at 550 °C and
delivers 6.3 MW. A part of the compressed CO2 bypasses the recuperator and is
heated by the flue gas instead. The design and two part-load strategies at
90, 70, 50 and 30 % flue gas flow are compared. Strategy S3 varies the CO2
inventory of the cycle, S5 keeps it constant.

**Source:** {cite:t}`Alfani2021`

```{benchmark-cases} sco2
```

## Deviations

Turbine and compressor power, mass flows, duties and net power agree within
0.6 %, with the exception of the cooling water. These values deviate more or
are not explained by the rounding of the paper:

- **Cooling water of the design:** TESPy needs 0.8 % more water, because the
  pump heats the water before it enters the heat rejection unit. The pump
  power is 1.6 % higher, half of it follows from the water flow. The cause of
  the other half is unknown.
- **Mean temperature difference of the heat rejection unit:** 22.0 K instead
  of 27.0 K at design, the cause is unknown.
- **Cycle efficiency of the design:** 0.02 percentage points lower, the
  cause is unknown.
- **Cooling water pump at part load:** the pump power is up to 0.03 MW lower
  (0.03 instead of 0.06 MW at 90 % load in S5). This is due to a
  simplification of the TESPy model, see below. The pump power reacts
  strongly to the size of the heat rejection unit.

### Part-load model

The paper calculates the heat transfer at part load from the geometry of the
heat exchangers, which it does not publish. The TESPy model scales the
product of heat transfer coefficient and area with the mass flows instead.

The paper keeps the flue gas in the stack at 150 °C and mixes both CO2
branches at the same temperature. With the scaled heat exchangers, both
conditions cannot be met together: at equal temperatures the stack would be 2
to 39 K too hot. The TESPy model therefore keeps the stack at 150 °C, and the
temperatures of the two branches differ by 2 to 8 K where they mix.

## Flowsheet

```{benchmark-flowsheets} sco2
```

(case-sco2_alfani_design)=
## Design

```{benchmark-case} sco2/sco2_alfani_design
```

(case-sco2_alfani_s3)=
## Part load, variable CO2 inventory (S3)

```{benchmark-case} sco2/sco2_alfani_s3
```

(case-sco2_alfani_s5)=
## Part load, constant CO2 inventory (S5)

```{benchmark-case} sco2/sco2_alfani_s5
```

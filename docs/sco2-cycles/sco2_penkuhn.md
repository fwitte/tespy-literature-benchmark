# sCO2 cycle configurations of Penkuhn and Tsatsaronis

Four closed supercritical CO2 power cycles with 100 MW net power and a
turbine inlet at 600 °C and 250 bar: a recuperated, a reheating, a
recompression and a modified recompression cycle. The temperatures that
follow from the machine efficiencies and the energy balances of the
recuperators, and the thermal efficiencies, are compared.

**Source:** {cite:t}`Penkuhn2018`

```{benchmark-cases} sco2_penkuhn
```

## Deviations

- **Thermal efficiency:** TESPy is 0.02 to 0.04 percentage points above
  Table 4 in all four cycles. The states of Table 5 with the efficiencies of
  Table 2 also give a higher efficiency than Table 4 prints, by 0.02 to 0.13
  percentage points.
- **Recompression cycle (c), four temperatures:** 0.03 to 0.19 K. Table 5
  prints other outlet temperatures for the compressor and the turbine of this
  cycle than for the same machines in the other cycles (123.26 instead of
  123.23 °C and 456.95 instead of 457.14 °C). TESPy meets the values of the
  other cycles.
- **Modified recompression cycle (d), outlet of the high temperature
  recuperator:** 0.06 K. The energy balance with the printed states gives
  386.65 °C, the table prints 386.74 °C.

All other temperatures agree within the rounding of the paper.

(case-penkuhn_recuperated)=
## Recuperated cycle (a)

```{benchmark-flowsheets} sco2_penkuhn recuperated
```

```{benchmark-case} sco2_penkuhn/penkuhn_recuperated
```

(case-penkuhn_reheating)=
## Reheating cycle (b)

```{benchmark-flowsheets} sco2_penkuhn reheating
```

```{benchmark-case} sco2_penkuhn/penkuhn_reheating
```

(case-penkuhn_recompression)=
## Recompression cycle (c)

```{benchmark-flowsheets} sco2_penkuhn recompression
```

```{benchmark-case} sco2_penkuhn/penkuhn_recompression
```

(case-penkuhn_modified_recompression)=
## Modified recompression cycle (d)

```{benchmark-flowsheets} sco2_penkuhn modified_recompression
```

```{benchmark-case} sco2_penkuhn/penkuhn_modified_recompression
```

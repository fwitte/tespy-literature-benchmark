# Combined cycle with triple-pressure reheat HRSG

Gas turbine combined cycle with a triple-pressure reheat heat recovery steam
generator (HRSG). Powers and temperatures of the design point are compared
with Table 1 of the paper.

**Source:** {cite:t}`Liu2018`

```{benchmark-cases} ccgt
```

## Deviations

- The stack temperature is 112.7 instead of 99.7 degC. Two values
  of Table 1 do not fit together in our calculation: cooling the flue gas to
  99.7 degC releases 38.1 MW in the low pressure economizer, but the printed
  approach temperature of 34.7 K lets the water take only 29.1 MW.
- The powers and the other temperatures differ by up to 0.4 MW and 2.3 K. The
  paper does not print the pressures of the cooling air bleeds, and the
  rounding of the printed inputs has an effect of the same size.

## Flowsheet

```{benchmark-flowsheets} ccgt
```

(case-ccgt_liu_design)=
## Combined cycle, design point (Table 1)

```{benchmark-case} ccgt/ccgt_liu_design
```

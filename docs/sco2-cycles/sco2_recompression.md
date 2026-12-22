# Simple and recompression sCO2 cycles

Closed supercritical CO2 Brayton cycles with 10 MW net power and a turbine
inlet at 550 °C and 250 bar: simple recuperated cycles and recompression
cycles for compressor inlet temperatures of 32 to 50 °C. The conductance of
the recuperators is given. The minimum temperature differences in the
recuperators, the turbine mass flow and the thermal efficiency are compared.

**Source:** {cite:t}`Dyreby2014`

```{benchmark-cases} sco2_recompression
```

## Deviations

All mass flows agree within the rounding of the thesis. Efficiencies and
temperature differences do as well, apart from these small differences:

- **Simple cycle at 32 °C:** the minimum temperature difference in the
  recuperator is 0.2 K larger and the efficiency 0.09 percentage points
  lower. The thesis divides the recuperators into 10 to 20 sub-heat
  exchangers and does not say how many were used for the tables. The result
  of this cycle varies by 0.26 K and 0.07 percentage points within that range.
- **Recompression cycles of Table 6.1:** the minimum temperature differences
  deviate by up to 0.3 K. The conductances are printed with two digits, and
  this rounding moves the temperature differences by the same amount.

(case-sco2_dyreby_simple_32)=
## Simple cycle, 32 °C and 80 bar

```{benchmark-flowsheets} sco2_recompression simple
```

```{benchmark-case} sco2_recompression/sco2_dyreby_simple_32
```

(case-sco2_dyreby_simple_50)=
## Simple cycle, 50 °C and 90 bar

```{benchmark-case} sco2_recompression/sco2_dyreby_simple_50
```

(case-sco2_dyreby_recompression_32)=
## Recompression cycle, 32 °C and 80 bar

```{benchmark-flowsheets} sco2_recompression recompression
```

```{benchmark-case} sco2_recompression/sco2_dyreby_recompression_32
```

(case-sco2_dyreby_recompression_50)=
## Recompression cycle, 50 °C and 100 bar

```{benchmark-case} sco2_recompression/sco2_dyreby_recompression_50
```

(case-sco2_dyreby_optimal_32)=
## Optimised recompression cycle, 32 °C and 77 bar

```{benchmark-case} sco2_recompression/sco2_dyreby_optimal_32
```

(case-sco2_dyreby_optimal_40)=
## Optimised recompression cycle, 40 °C and 90 bar

```{benchmark-case} sco2_recompression/sco2_dyreby_optimal_40
```

(case-sco2_dyreby_optimal_50)=
## Optimised recompression cycle, 50 °C and 100 bar

```{benchmark-case} sco2_recompression/sco2_dyreby_optimal_50
```

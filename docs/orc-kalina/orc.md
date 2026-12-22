# ORC test rig in off-design

Organic Rankine cycle (ORC) test rig with 3 kW electric power and R245fa as
working fluid, solved at its 45 measured operating points with two families
of component models of the paper. Compared are the results of the paper's own
models: the thermal efficiency per point (Fig. 12a) and the cycle
temperatures of one point (Fig. 10).

**Source:** {cite:t}`Dickes2017`

```{benchmark-cases} orc
```

## Deviations

The paper does not print the fitted parameters of its component models. They
are fitted here to the same measurements, so the two sets of models are not
identical.

- **Thermal efficiency:** TESPy differs by up to 5 % (constant efficiency
  models) and 9 % (polynomial models) of the value.
- **Expander exhaust temperature:** 2.7 K (constant efficiency models) and
  2.3 K (polynomial models) lower than in the paper. The paper's models give
  1.3 and 1.8 K more than the measured 78.5 °C, the models fitted here 1.4 and
  0.5 K less.
- **Condenser supply temperature, constant efficiency models:** 3.4 K lower,
  because the colder expander exhaust enters the recuperator in front of it.

## Flowsheet

```{benchmark-flowsheets} orc
```

(case-orc_dickes_orc1_csteff)=
## Constant efficiency models (CstEff)

```{benchmark-case} orc/orc_dickes_orc1_csteff
```

(case-orc_dickes_orc1_poleff)=
## Polynomial regression models (PolEff)

```{benchmark-case} orc/orc_dickes_orc1_poleff
```

# Kalina cycle Unterhaching

Ammonia-water Kalina cycle of the geothermal power plant Unterhaching. The
paper describes four part-load models of the plant. They are rebuilt with
its measured boundary conditions and compared with the model results it
prints in Fig. 8: the gross power at the maximum operating point MP and four
part-load points P1 to P4, and the working fluid mass flow.

**Source:** {cite:t}`Dawo2019`

```{benchmark-cases} kalina
```

## Deviations

- **Literature model, power at MP:** 5.5 % below the paper. The paper's
  literature model gives 3.2 % more power at this point than its design
  point model, although its equations return the design values there. The
  rest comes from the higher mass flow of the paper's model.
- **Literature model, power at P1 to P4 and mass flow at P4:** 5 to 9 % and
  3.8 % below the paper. The higher mass flow of the paper explains at most
  2.5 %, the cause of the rest is unknown.
- **Design point model, power at P2 and P4 and mass flow at P4:** 3.2 to 3.6 %
  below the paper. With the higher mass flow of the paper as design input they
  are still 1.8 to 2.6 % below. The cause of the rest is unknown.
- **Model-5, mass flow at MP:** 5.3 % below the paper. The paper's model
  gives 4.2 % more than the mass flow in its Table 2, and the condensation
  pressure level used here reduces the mass flow by 1.4 %.

The other values differ by up to 4 %. The paper's models circulate 2 to 4 %
more working fluid at MP than the design value of its Table 2, which is set
here, and the paper does not state the pressure of the condensation levels of
Model-5.

## Flowsheet

```{benchmark-flowsheets} kalina
```

(case-kalina_unterhaching_design_point)=
## Design point model

```{benchmark-case} kalina/kalina_unterhaching_design_point
```

(case-kalina_unterhaching_literature)=
## Literature model

```{benchmark-case} kalina/kalina_unterhaching_literature
```

(case-kalina_unterhaching_model4)=
## Model-4

```{benchmark-case} kalina/kalina_unterhaching_model4
```

(case-kalina_unterhaching_model5)=
## Model-5

```{benchmark-case} kalina/kalina_unterhaching_model5
```

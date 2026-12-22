# Double-stage ORC Kirchstockach

Double-stage organic Rankine cycle (ORC) of the 5.5 MW geothermal power plant
Kirchstockach with R245fa as working fluid. Compared are the design
simulation with RefProp (Table 3) and the variation of the geothermal water
flow through the low temperature preheater of the high temperature module
(Fig. 6).

**Source:** {cite:t}`Heberle2015`

```{benchmark-cases} orc_kirchstockach
```

## Deviations

- **Pump power, design:** 3.9 % (high temperature module) and 9.1 % (low
  temperature module) below Table 3. The pump efficiencies in the text of the
  paper, 52 and 50 %, do not fit together with the printed powers in our
  calculation, which gives 50 and 46 %.
- **Injection temperature (H), design:** 0.05 K below Table 3. The printed
  temperature is higher than the ones of both streams that are mixed there.

The other values of the design agree within 0.6 K and 0.8 %. Most of these
differences come from the equation of state of R245fa: with the older one that
RefProp contained at the time of the paper they nearly vanish. The curves of
Fig. 6 were calculated with another property library (StanMix). They agree
within 0.6 K and 1.4 %.

## Flowsheet

```{benchmark-flowsheets} orc_kirchstockach
```

(case-kirchstockach_design)=
## Design

```{benchmark-case} orc_kirchstockach/kirchstockach_design
```

(case-kirchstockach_fig6)=
## Mass flow variation of the low temperature preheater

```{benchmark-case} orc_kirchstockach/kirchstockach_fig6
```

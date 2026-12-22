# SEGS power block in part load

Steam power block of a 30 MWe parabolic trough plant (SEGS) with reheat, five
feedwater preheaters and a feedwater tank. The design case VP4 and the part
loads VP3 and VP2 are compared with the printed heat balances of the report,
the heat transfer capabilities of the design case with Table 3.

**Source:** {cite:t}`Lippke1995`

```{benchmark-cases} segs
```

## Deviations

- Cooling water outlet: the printed temperatures are 0.1 to 0.2 K higher than
  the heat balance of the same figure gives.
- Shaft power at design: the figure prints 36067 kW, the stage powers of
  Table 3 add up to 36082.5 kW, as in the model.
- Heat transfer capabilities: for the condenser (-5.3 %), the superheater,
  the first high pressure preheater and the first low pressure preheater
  (+1.6 to +1.9 %) Table 3 and the states of Fig. 4 do not fit together in our
  calculation. The second high pressure preheater (+6.4 %) reacts to the steam
  properties. The steam generator (+6.2 %) depends on our assumption of two
  zones.
- Part load: all other temperatures agree within 0.6 K, except the first high
  pressure extraction (0.9 to 1.1 K, steam properties of the report) and a
  mixture of two small flows at VP2 (4.7 K, rounding of the printed flows).

## Flowsheet

```{benchmark-flowsheets} segs
```

(case-segs_lippke_design)=
## Design case VP4, 100 % solar load

```{benchmark-case} segs/segs_lippke_design
```

(case-segs_lippke_vp3)=
## Part load VP3, 31.8 MWe gross

```{benchmark-case} segs/segs_lippke_vp3
```

(case-segs_lippke_vp2)=
## Part load VP2, 23.7 MWe gross

```{benchmark-case} segs/segs_lippke_vp2
```

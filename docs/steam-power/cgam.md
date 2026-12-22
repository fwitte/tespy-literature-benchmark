# CGAM cogeneration plant

The CGAM problem of Bejan, Tsatsaronis and Moran: a 30 MW gas turbine with
air preheater and a heat recovery steam generator producing 14 kg/s of
saturated steam at 20 bar. The results are compared with those of an Ebsilon
Professional model with the same inputs.

**Source:** {cite:t}`Witte2022CGAM`, {cite:t}`Hofmann2022ECOS`

```{benchmark-cases} cgam
```

## Deviations

All values agree within 0.6 K and 0.2 %. The remaining differences come from
the ideal gas property data: between the states of the Ebsilon table, the
enthalpy differences calculated with CoolProp deviate by up to 0.14 %.

## Flowsheet

```{benchmark-flowsheets} cgam
```

(case-cgam_design)=
## Design point against Ebsilon Professional

```{benchmark-case} cgam/cgam_design
```

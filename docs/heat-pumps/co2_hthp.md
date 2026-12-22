# Transcritical CO2 heat pump for process steam

Heat pump with transcritical CO2 that produces process steam. Version 1 has a
turbine, version 2 in addition a bypass around the economizer, and version 3
replaces the turbine of version 2 with a throttle. The case compares the COP
and the high pressure for steam at 6 bar and 200 °C (LP steam) and at 31 bar
and 300 °C (MP steam).

**Source:** {cite:t}`Steinberg2025`

```{benchmark-cases} co2_hthp
```

## Deviations

- **All values**: up to 1.6 % in the COP and 3 % in the high pressure. The
  paper estimates the pressure losses of the heat exchangers but does not print
  them. The model uses one relative pressure loss (4.4 %) for all of them,
  fitted together with the mechanical efficiency to version 1 with MP steam.
  Version 1 with MP steam is therefore not compared. Version 1 with LP steam
  would need a pressure loss of 6.8 % to meet the published high pressure.
- **High pressure of version 3**: an input (300 bar), therefore not compared.

## Flowsheets

```{benchmark-flowsheets} co2_hthp
```

(case-co2_hthp_steinberg_versions)=
## Three versions for two steam demands (Table 2)

```{benchmark-case} co2_hthp/co2_hthp_steinberg_versions
```

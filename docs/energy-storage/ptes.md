# Brayton pumped thermal energy storage

Storage of electricity as heat. When charging, an air cycle works as a heat
pump and heats molten salt to 560 °C and cools pressurised water. When
discharging, a second air cycle uses both storages to deliver 10 MW of
electricity. The round trip efficiency of four operating points is compared,
for the efficiency optimum also temperatures, powers and heat duties.

**Source:** {cite:t}`Guan2026`

```{benchmark-cases} ptes
```

## Deviations

- **Round trip efficiency of the point HPR:** 40.27 % instead of 39.20 %,
  the cause is unknown. The other three points agree within the rounding of
  the paper.
- **Heat duties of the efficiency optimum:** 0.01 to 0.03 MW higher (up to
  0.2 %). The states printed in the paper also give the higher values for
  HEX 1 and HEX 2. The heat duty of the cooler HEX 6 and its inlet temperature
  (0.16 K) differ because the energy balance of the water storage does not
  close with the printed states in our calculation.
- **Pressure of the water storage:** 31.8 instead of 31.3 bar. The text of
  the paper asks for 5 % above the saturation pressure, the printed value is
  only 3.6 % above.

The remaining temperatures and powers of the efficiency optimum agree within
0.015 K and 3 kW. The paper calculates air as a mixture, TESPy as one
pseudo-pure fluid, which explains these small differences.

## Flowsheet

```{benchmark-flowsheets} ptes
```

(case-ptes_guan_opt)=
## Efficiency optimum (OPT)

```{benchmark-case} ptes/ptes_guan_opt
```

(case-ptes_guan_eq)=
## Equal discharging pressure ratios (EQ)

```{benchmark-case} ptes/ptes_guan_eq
```

(case-ptes_guan_hpr)=
## High first-stage discharging pressure ratio (HPR)

```{benchmark-case} ptes/ptes_guan_hpr
```

(case-ptes_guan_mlc)=
## Minimum levelized cost of storage (MLC)

```{benchmark-case} ptes/ptes_guan_mlc
```

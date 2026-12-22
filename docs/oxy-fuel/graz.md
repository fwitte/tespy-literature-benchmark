# Graz Cycle

Power plant that burns natural gas with oxygen instead of air, so that the
exhaust consists of steam and CO2. The steam is condensed and the CO2 can be
stored. The working fluid is a mixture of both, its composition is a result of
the model. The design of a plant with 75 MW net power is compared with Sanz et
al., a plant with 61 MW at full load and at part load down to 40 % with
Mitterrutzner et al.

**Sources:** {cite:t}`Sanz2005`, {cite:t}`Mitterrutzner2022`

```{benchmark-cases} graz
```

## Deviations

Most values of this cycle deviate by more than the rounding of the papers. The
net efficiency of the design is 52.4 % instead of 52.6 %, the net power at
full load of the second plant agrees within 0.1 %.

**Design of Sanz et al.:**

- **Outlet temperatures of the compressors:** 4 K higher for the recycled gas
  (C1 and C2) and 24 K higher for the CO2 (C3 and C4). The states in the flow
  sheet of the paper need isentropic efficiencies of 90 to 95 %, its table of
  assumptions gives 88 % and 78 %. The model uses the latter.
- **High pressure steam:** 4 K hotter at the turbine inlet. The paper
  includes a heat loss between superheater and turbine that it does not
  state.
- **Mass flows and composition:** within 1.5 % and 0.3 percentage points. The
  carbon balance of the flow sheet and, with the property data of the model,
  the energy balance of the combustor do not close in our calculation.
- The other deviations are below 2 % and their cause is unknown, with the
  exception of the water that leaves the cycle (4 %), a small difference of two
  large flows.

**Full load of Mitterrutzner et al.:**

- **CO2 flow:** 4 % higher, because the TESPy model has no cooler behind the
  last CO2 compressor and more water stays in the CO2.
- **Oxygen flow:** 3 % lower. In the table of the paper, the oxygen flow and
  the power of the oxygen supply do not fit together in our calculation.
- The recycled mass flow and the powers are up to 3 % higher, the cause is
  unknown.

**Part load of Mitterrutzner et al.:** the deviations grow towards low load.

- **Net power:** 0.5 % higher at 90 % load and 6.0 % higher at 40 % load. The
  cause is unknown.
- **Temperatures:** exhaust gas and high pressure steam are up to 12 K colder,
  the inlet of the low pressure turbine is up to 10 K hotter. The paper does
  not publish its model of the cooled turbine. A lower turbine efficiency at
  part load would bring these temperatures to within 3 K, but only explain a
  small part of the higher net power.
- **Inlet temperature of the compressor C1:** it falls to 92 °C at 40 % load,
  in the paper to 81 °C. It follows from the temperature of the feed water,
  for which the paper does not print the part-load conditions.

In part load, the bleed and the deaerator follow the pressure of the exhaust
gas, which falls to 0.53 bar at 40 % load. The small power to compress the gas
of the bleed back to 1 bar is not modelled.

The efficiencies of the second paper are not compared, because in our
calculation they do not fit together with the powers of the same table.

## Flowsheet

```{benchmark-flowsheets} graz
```

(case-graz_sanz_design)=
## Design of Sanz et al. (2005)

```{benchmark-case} graz/graz_sanz_design
```

(case-graz_mitterrutzner_design)=
## Full load of Mitterrutzner et al. (2022)

```{benchmark-case} graz/graz_mitterrutzner_design
```

(case-graz_mitterrutzner_s3)=
## Part load of Mitterrutzner et al. (2022), strategy S3

```{benchmark-case} graz/graz_mitterrutzner_s3
```

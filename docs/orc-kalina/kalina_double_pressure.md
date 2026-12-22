# Kalina double pressure cycles

Kalina cycle system 11 (KCS 11) and three double pressure Kalina cycles
derived from it (KCS 111a, 112a and 112b), driven by flue gas at 413.15 K.
Compared are the state tables, the net power and the heat input at the base
condition, for KCS 11 also the net power and heat input at the optima for
three flue gas temperatures. The fourth cycle of the paper, KCS 111b, is not
modelled, because its state table has no flow through the high pressure
stage.

**Source:** {cite:t}`Bahrampoury2017`

```{benchmark-cases} kalina_double_pressure
```

## Deviations

- **KCS 111a:** the outlet temperature of the low pressure evaporator is
  5.5 K above the paper, and the values that follow from it deviate as well,
  among them the net power (2.7 % below the paper). The specified pinch of 8 K
  is met at two temperatures, 358.9 K and 367.7 K, on both sides of the
  362.1 K in the paper. The model finds the higher one.
- **KCS 11 at the optima, heat input:** 3.2, 2.1 and 1.0 % above the paper at
  383.15, 413.15 and 443.15 K. The cause is unknown.

The other values differ, because the paper uses REFPROP 9.1 and TESPy the
IAPWS G4-01 formulation for ammonia-water: temperatures by up to 1.6 K,
ammonia mass fractions by up to 0.008, the condensation pressure by 3 % and
net power and heat input by up to 3 %.

## Flowsheet

```{benchmark-flowsheets} kalina_double_pressure
```

(case-kcs11)=
## KCS 11 at the base condition

```{benchmark-case} kalina_double_pressure/kcs11
```

(case-kcs111a)=
## KCS 111a at the base condition

```{benchmark-case} kalina_double_pressure/kcs111a
```

(case-kcs112a)=
## KCS 112a at the base condition

```{benchmark-case} kalina_double_pressure/kcs112a
```

(case-kcs112b)=
## KCS 112b at the base condition

```{benchmark-case} kalina_double_pressure/kcs112b
```

(case-kcs11_optima)=
## KCS 11 at the optima

```{benchmark-case} kalina_double_pressure/kcs11_optima
```

# Geothermal trigeneration

Organic Rankine cycle (ORC) with R1233zd(E) and absorption chiller with a
lithium bromide solution (LiBr-water) of the geothermal trigeneration plants
of the paper. Compared are the validation cases of its appendix and the
coefficient of performance (COP) of the chiller in Fig. 4. The five plant
layouts of the paper are not modelled: it compares them by annual values,
and the hourly demand profiles, the part load scaling of the heat exchangers
and the condenser operation behind these values are not published.

**Source:** {cite:t}`Schifflechner2023`

```{benchmark-cases} trigeneration
```

## Deviations

- **Absorption chiller, values of Florides et al.:** the heat flows of
  condenser and absorber differ by 1.1 %. In the original cycle, 2.5 % of the
  refrigerant leave the evaporator as liquid, which the inputs of the paper
  do not include.
- **Absorption chiller, values of the paper's own model:** the heat flows of
  evaporator and condenser and the pump work are 0.5 to 0.6 % below the
  paper. The cause is unknown.

The COP curve agrees within the reading accuracy of the figure. The turbine
power of the two ORC agrees within 0.7 % and the reinjection temperature
within 1.1 K. These differences are smaller than the effect of rounded or
unpublished inputs.

(case-trigen_orc_standalone)=
## ORC of the paper

```{benchmark-flowsheets} trigeneration standalone_orc
```

```{benchmark-case} trigeneration/trigen_orc_standalone
```

(case-trigen_orc_heberle)=
## ORC of Heberle et al. with internal heat exchanger

```{benchmark-flowsheets} trigeneration heberle_orc
```

```{benchmark-case} trigeneration/trigen_orc_heberle
```

(case-trigen_chiller_cop)=
## COP curve of the absorption chiller

```{benchmark-flowsheets} trigeneration absorption_chiller
```

```{benchmark-case} trigeneration/trigen_chiller_cop
```

(case-trigen_chiller_florides)=
## Absorption chiller of Florides et al.

```{benchmark-case} trigeneration/trigen_chiller_florides
```

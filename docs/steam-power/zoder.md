# Gas turbine and combined cycle with district heating

The 400 MW gas turbine of Zoder et al. with the combustion chamber split
into reaction, excess air and cooling air mixing (turbine inlet temperature
after ISO 2314). The open cycle is compared with the characteristic maps of
Fig. 6. The combined cycle with three-pressure reheat heat recovery steam
generator and three heating condensers is shown without reference values,
because the paper publishes none.

**Source:** {cite:t}`Zoder2018`

```{benchmark-cases} zoder
```

## Deviations

- The specific work is 1.3 to 6.2 % and the efficiency 1.3 to 3.0 % higher
  than in the paper, the cause is not known. The paper gives a mechanical and
  a volumetric efficiency of 0.995 without saying how it applies them. We
  tested them once, both and squared on compressor and expander, on the net
  shaft power only and on both: none of these explains the difference over the
  whole map.
- The exhaust temperature is 0.1 to 0.5 K lower than in the paper. This is
  more than the reading accuracy of the figure, the cause is not known.

(case-zoder_gt)=
## Open cycle gas turbine, characteristic maps of Fig. 6

```{benchmark-flowsheets} zoder gas_turbine
```

```{benchmark-case} zoder/zoder_gt
```

(case-zoder_ccgt)=
## Combined cycle with district heating, without reference values

```{benchmark-flowsheets} zoder ccgt
```

```{benchmark-case} zoder/zoder_ccgt
```

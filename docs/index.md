# TESPy literature benchmark

This project is an experiment with two goals: to show the variety of thermal
plants that can be modelled with [TESPy](https://github.com/oemof/tespy), and to
benchmark TESPy against results from the literature.

For this, published models are rebuilt in TESPy, from heat pumps, ORC and Kalina
cycles to gas turbines, steam power plants, sCO2 and oxy-fuel cycles and energy
storage. Each model gets the inputs given in the publication, and its results are
compared value by value with the published ones. Differences larger than the
rounding of the publication are documented with their reason, as far as it is
known.

```{benchmark-overview}
```

## How to read a case

Every page starts with the deviations of its model family. Each case then
shows, from top to bottom:

- **Figures of the publication**, if the case recreates any: the published
  values as circles, TESPy as lines. In plots of model values over measured
  values, TESPy is shown as dots.
- **Inputs**: what is set on the components and connections of the model, and
  its user defined equations. For several operating points there is one table
  with the inputs all points share and one with the inputs that change.
- **Compared values**: the published and the TESPy value, their difference, the
  rounding of the published value and a note that explains the difference, if
  its cause is known. A click on a column head sorts the table, the text field
  filters it.
- **Notes**: assumptions of the model and values of the publication that do not fit
  together in our calculation.

Cases with offdesign solves have a design and an offdesign section. No relative
difference is given for temperatures in degC.

The details are described on the page [Method](method.md).

## Questions and contributions

Did you find a mistake, do you know the cause of an unexplained difference, or
would you like to add a model? You are welcome to get in touch:

- Mistakes, explanations and suggestions for further publications: open an
  issue in the GitHub repository of this benchmark.
- Corrections and new models: open a pull request. `CONTRIBUTING.md` in the
  repository describes how a model and its reference values are set up.
- Questions about TESPy itself: use the
  [TESPy discussions](https://github.com/oemof/tespy/discussions).

```{toctree}
:hidden:

method
literature
```

```{toctree}
:hidden:
:maxdepth: 2
:caption: Model families

heat-pumps/index
orc-kalina/index
steam-power/index
sco2-cycles/index
oxy-fuel/index
energy-storage/index
```

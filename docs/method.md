# Method

## Models and cases

Each model family is a plant of one publication rebuilt as a TESPy model. A
case is one comparison: a design point, a set of operating points or a sweep. The model gets the same inputs as the model of
the publication. Where the publication does not give an input, the assumption
is stated in the notes of the case.

The benchmark cases were implemented with the assistance of
[Claude Code](https://claude.com/claude-code).

## Reference values

The reference values come from the tables of the publications or are digitized
from their figures, and every value is listed with its source.

- Only results are compared. Inputs of the model, and values that merely repeat
  an input, are listed with the inputs of the case.
- Only results of the published *models* are compared. Measured plant data are
  boundary conditions where the publication uses them as such. Error figures of
  the published models against measurements (RMSD, RMSE, MAPE) are left out.
- Compared are mass flows, pressures, temperatures and temperature
  differences, compositions, vapour qualities inside the two-phase region,
  power and heat, heat transfer capacities (UA) and key figures such as the
  efficiency or the COP.
- Enthalpy, entropy, exergy, volume flows and volumes are not compared. They
  depend on the reference state or the density of the property library.

## Differences

The rounding of a published value is half of its last printed digit, or the
reading accuracy for a value digitized from a figure. A smaller difference
needs no explanation. For a larger one the note names the cause, as far as it
is known:

- a known difference between the two models, for example another property
  library,
- values of the publication that do not fit together in our calculation,
- an input or method the publication does not give,
- a simplification of the TESPy model.

If the cause is unknown, the note is empty. A dash instead of the TESPy value
means that the model does not produce the value.

Roundings in percentage points are given as "pp", relative ones as "%".

## Kind of a value

- **Network**: key figures of the whole plant, for example the net power.
- **Components**: values of a single component, for example the power of a
  compressor or the heat of a heat exchanger.
- **Connections**: the state of a stream.

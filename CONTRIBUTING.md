# Working on the benchmark

## Layout

- `benchmark_tools.py`: the harness (`Case`, `run`, comparison).
- `run_all.py`: runs all or selected cases.
- `<family>/`: one plant family with its model (TESPy `ModelTemplate`),
  `reference_*.py` (published values, tolerances, notes) and `cases.py`
  (what a case solves and compares). `flowsheet_*.svg` are its flowsheets, in
  light and dark.
- `<family>/<case>/`: `tespy_model.py` runs one case and writes `results.json`
  next to it, which the website reads.
- `docs/`: the website. The pages are written by hand, the tables and figures
  come from the `results.json` files at build time. `docs/families.py` lists
  the cases, flowsheets and figures of every page.

## Reference tables

- One row per published value with its source. Inputs of the model do not
  belong in the table, and neither do values that only repeat an input.
  A run prints the values that are equal to the reference as a hint.
- `atol` and `rtol` are the rounding of the published value (half the last
  printed digit) or the reading accuracy of a figure, nothing else.
- `model_atol` and `model_rtol` cover a known difference between the models.
  The column `reason` names it. The website shows it as the note of a value
  whose difference is larger than the rounding, but within this tolerance.
- `note` explains the deviation of a single value.

If the cause of a difference is not known, the reason or note stays empty.

A case solves through `Case.solve_step(mode, point=..., section=...)`. It
records the inputs of every operating point and checks every solution: no
heat exchanger may move heat from cold to hot or cross temperatures at its
ends.

## Publishing results

Run the cases, check the changes of the `results.json` files and commit them.
Every push to `main` builds the website from the committed results, nothing is
solved in CI. Publications and their figures are cited, not committed.

## Model code

A model file reads like an example in the TESPy docs: structure and
specifications are written out, so that the flowsheet of the paper can be
followed line by line. `brayton_heat_pump/brayton.py` is the reference.

- **Order**: components, connections, specifications, starting values,
  results.
- **Components**: one named attribute per component
  (`self.compressor = Compressor("C")`), no dicts or lists of components.
- **Connections**: one `Connection(...)` line per connection with the state
  label of the paper, grouped per stream (working fluid, heat sink, ...)
  with one `add_conns` per group. No helper that creates connections.
- **Specifications**: in `set_specifications`, one `set_attr` line per
  component and connection, grouped (machines, heat exchangers, working
  fluid, secondary streams). Nothing is specified while the topology is
  built, and there are no loops over components. A specification that is
  left out on purpose gets a comment with the reason.
- **Variants** of a cycle write out their complete topology and
  specifications. They do not override parts of a parent through hook
  methods. Shared between variants are the input defaults, the solution
  procedure and helpers for results.
- **Results** name the components explicitly as well.
- **Section comments** of one line (`# components`,
  `# working fluid, state numbers of Fig. 1`) structure the methods.
- **Module docstring**: the topology in prose with the state numbers of
  the paper, and a list of the specifications.

Exceptions: a sub-system that is repeated within one plant or shared by
many variants of a family may stay a block (a class or function that builds
it, e.g. `heat_pumps/blocks.py`), and a structure with a number of units as
an input may loop over the units. Inside a block the rules above apply, and
the plant that uses blocks lists them and writes out the connections
between them.

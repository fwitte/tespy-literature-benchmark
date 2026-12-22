# TESPy literature benchmark

Published models of thermal plants, rebuilt with
[TESPy](https://github.com/oemof/tespy) and compared value by value with the
published results. Every difference that is larger than the rounding of the
publication is listed together with its reason, as far as it is known.

The website (built from `docs/`) shows the flowsheets, the inputs, the
recreated figures and the comparison of every case. How the comparison works
is described in [docs/method.md](docs/method.md).

## Models

| Models | Page |
|---|---|
| **Heat pumps** | |
| Ammonia heat pumps in series (HP-21) | [hp21](docs/heat-pumps/hp21.md) |
| Ammonia heat pump configurations and COP map (HP-19) | [hp19](docs/heat-pumps/hp19.md) |
| Ammonia heat pumps with oil-cooled screw compressors (HP-18) | [hp18](docs/heat-pumps/hp18.md) |
| Heat pumps with zeotropic mixtures | [zeotropic_heat_pump](docs/heat-pumps/zeotropic_heat_pump.md) |
| Transcritical CO2 heat pump for process steam | [co2_hthp](docs/heat-pumps/co2_hthp.md) |
| Reversed Brayton heat pumps | [brayton_heat_pump](docs/heat-pumps/brayton_heat_pump.md) |
| **ORC and Kalina cycles** | |
| ORC test rig in off-design | [orc](docs/orc-kalina/orc.md) |
| Double-stage ORC Kirchstockach | [orc_kirchstockach](docs/orc-kalina/orc_kirchstockach.md) |
| Kalina cycle Unterhaching | [kalina](docs/orc-kalina/kalina.md) |
| Kalina double pressure cycles | [kalina_double_pressure](docs/orc-kalina/kalina_double_pressure.md) |
| Geothermal trigeneration: ORC and absorption chiller | [trigeneration](docs/orc-kalina/trigeneration.md) |
| **Gas turbines, combined cycles and steam power** | |
| Combined cycle with triple-pressure reheat HRSG | [ccgt](docs/steam-power/ccgt.md) |
| Gas turbine and combined cycle with district heating | [zoder](docs/steam-power/zoder.md) |
| Aero-derivative gas turbine LM2500+ | [lm2500](docs/steam-power/lm2500.md) |
| CGAM cogeneration plant | [cgam](docs/steam-power/cgam.md) |
| SEGS power block | [segs](docs/steam-power/segs.md) |
| Geothermal CHP plant Hellisheidi | [hellisheidi](docs/steam-power/hellisheidi.md) |
| **sCO2 cycles** | |
| Simple and recompression cycles | [sco2_recompression](docs/sco2-cycles/sco2_recompression.md) |
| Cycle configurations of Penkuhn and Tsatsaronis | [sco2_penkuhn](docs/sco2-cycles/sco2_penkuhn.md) |
| Waste heat recovery cycle | [sco2](docs/sco2-cycles/sco2.md) |
| **Oxy-fuel cycles and energy storage** | |
| Graz Cycle | [graz](docs/oxy-fuel/graz.md) |
| Brayton pumped thermal energy storage | [ptes](docs/energy-storage/ptes.md) |

The publications are listed in [docs/references.bib](docs/references.bib).
They are cited, not included.

## Run the models

With [uv](https://docs.astral.sh/uv/):

```bash
uv sync
uv run python heat_pumps/hp21_c1a/tespy_model.py   # one case
uv run python run_all.py kalina sco2               # cases whose path contains a pattern
uv run python run_all.py --jobs 4                  # all cases, four at a time
```

A case prints its comparison and writes it to `results.json` in its folder.
The heat pump with zeotropic mixtures needs a REFPROP installation and is
skipped without it.

## Build the website

```bash
uv sync --group docs
uv run sphinx-build -b html docs docs/_build
```

The website is built from the committed results, no model is solved.

## Questions and contributions

Open an issue if you find a mistake, know the cause of an unexplained
difference or want to suggest a publication. Corrections and new models are
welcome as pull requests, [CONTRIBUTING.md](CONTRIBUTING.md) describes how the
repository is organized and how to add a model. For questions about TESPy
itself, use the [TESPy discussions](https://github.com/oemof/tespy/discussions).

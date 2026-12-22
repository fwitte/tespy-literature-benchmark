"""Transcritical CO2 high temperature heat pump for process steam, three
versions and two steam demands.

Steinberg, Glos et al. (2025), 6th European sCO2 Conference, doi:10.17185/duepublico/83312, Table 2.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cases import Versions  # noqa: E402

from benchmark_tools import run  # noqa: E402


class Model(Versions):
    pass


if __name__ == "__main__":
    run(Model, __file__)

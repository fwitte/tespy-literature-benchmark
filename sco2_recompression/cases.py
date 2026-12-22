"""Benchmark cases of the sCO2 cycles after Dyreby (2014)."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE.parent))

from benchmark_tools import Case  # noqa: E402

import recompression  # noqa: E402
import reference_recompression  # noqa: E402


class DyrebyDesign(Case):
    """One design of Tables 6.1 and 6.2."""

    source = reference_recompression.SOURCE
    notes = reference_recompression.NOTES
    tolerances = reference_recompression.TOLERANCES
    design = None

    def reference_table(self):
        return reference_recompression.reference().xs(self.design, level="design", drop_level=False)

    def build(self):
        self.model = recompression.create(self.design)
        self.nw = self.model.nw

    def results(self):
        return self.model.results(self.design)


"""Sphinx configuration of the TESPy literature benchmark website."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "_ext"))

project = "TESPy literature benchmark"
author = "Francesco Witte"
copyright = "2026, Francesco Witte"

extensions = ["myst_parser", "sphinx_copybutton", "sphinxcontrib.bibtex", "benchmark_site"]
# repository of the model code, e.g. "https://github.com/<owner>/<repo>"; while empty,
# the cases show the source paths without links
benchmark_repository = ""
benchmark_branch = "main"
bibtex_bibfiles = ["references.bib"]
bibtex_default_style = "unsrt"
bibtex_reference_style = "label"
myst_enable_extensions = ["colon_fence"]
source_suffix = {".rst": "restructuredtext", ".md": "markdown"}
exclude_patterns = ["_build"]

html_theme = "furo"
html_title = "TESPy literature benchmark"
html_static_path = ["_static"]
html_css_files = ["tespy.css", "benchmark.css"]
# look of the TESPy documentation
html_theme_options = {
    "light_logo": "images/logo_tespy_mid.svg",
    "dark_logo": "images/logo_tespy_mid_darkmode.svg",
    "light_css_variables": {
        "color-link": "#1f567d",
        "color-sidebar-link-text--top-level": "#1f567d",
    },
    "dark_css_variables": {
        "color-link": "#4a7ca3",
        "color-sidebar-link-text--top-level": "#4a7ca3",
    },
}
html_favicon = "_static/images/logo_tespy_small.svg"

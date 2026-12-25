"""Sphinx configuration for the ClaudApter documentation site."""

from pathlib import Path

import tomllib

ROOT = Path(__file__).resolve().parents[1]

project = "ClaudApter"
author = "HaianCao"
copyright = "HaianCao"
try:
    release = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
except (OSError, KeyError):
    release = "unknown"
version = release

extensions = ["myst_parser", "sphinx_design", "sphinx_copybutton"]
source_suffix = {".md": "markdown"}
root_doc = "index"
exclude_patterns = ["_build", "images/README.md"]

myst_enable_extensions = ["colon_fence", "deflist", "attrs_inline"]
myst_heading_anchors = 3
copybutton_prompt_text = r"^\$ |^PS> "
copybutton_prompt_is_regexp = True

templates_path = ["_templates"]
html_theme = "furo"
html_title = f"ClaudApter {release}"
html_static_path = ["_static"]
html_css_files = [
    "https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;600&display=swap",
    "site.css",
]
html_favicon = "_static/favicon.png"
_FONTS = {
    "font-stack": "Inter, system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif",
    "font-stack--monospace": "'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace",
}
html_theme_options = {
    "light_logo": "logo-light-icon.png",
    "dark_logo": "logo-dark-icon.png",
    "sidebar_hide_name": False,
    "light_css_variables": {
        **_FONTS,
        "color-brand-primary": "#ad572a",
        "color-brand-content": "#91421e",
        "color-brand-visited": "#91421e",
    },
    "dark_css_variables": {
        **_FONTS,
        "color-brand-primary": "#f0a878",
        "color-brand-content": "#f0a878",
        "color-brand-visited": "#f0a878",
        "color-background-primary": "#111114",
        "color-background-secondary": "#17171c",
    },
    "source_repository": "https://github.com/HaianCao/ClaudApter/",
    "source_branch": "main",
    "source_directory": "docs/",
}

# Some guides link to repository files outside the docs tree.
suppress_warnings = ["myst.xref_missing"]
